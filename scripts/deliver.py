"""Compilar, empaquetar y probar localmente un commit de Unreal Engine 5 en Win64."""
import argparse
from contextlib import contextmanager, nullcontext
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import engine

STEPS = {"feature": 10, "fix": 1}
SMOKE = "Tools/batch/playtest.json"
BAD_LOG = re.compile(r"Fatal error:|Unhandled Exception|Assertion failed:|Ensure condition failed|Log\w+:\s*(?:Error|Fatal):", re.I)


def check(test, why):
    if not test:
        raise ValueError(why)


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                            encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    check(not result.returncode, result.stderr.strip()[-500:] or f"Error de git {args[0]}")
    return result.stdout.strip()


def inspect(game, ref=None):
    """Use only the requested commit, even if a different branch is checked out."""
    if ref:
        check(Path(git(game, "rev-parse", "--show-toplevel")).resolve() == game, "Indica la raíz del proyecto")
        sha = git(game, "rev-parse", "--verify", "--end-of-options", ref+"^{commit}")
        names = git(game, "ls-tree", "--name-only", sha).splitlines()
        projects = [n for n in names if n.endswith(".uproject")]
    else:
        sha = None
        projects = [p.name for p in game.glob("*.uproject")]
    check(len(projects) == 1, f"Se necesita un único .uproject en la raíz de {game} ({ref or 'disco'})")
    name = Path(projects[0]).stem
    check(re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,47}", name), "Nombre de proyecto inválido")
    descriptor = json.loads(git(game, "show", f"{sha}:{projects[0]}").lstrip("\ufeff")) if ref else engine.read(game/projects[0])
    check(isinstance(descriptor, dict), "Descriptor .uproject inválido")
    for target in (f"Source/{name}.Target.cs", f"Source/{name}Editor.Target.cs"):
        if ref:
            git(game, "cat-file", "-e", f"{sha}:{target}")
        else:
            check((game/target).is_file(), f"Falta {target}. Este flujo necesita los targets C++ Game y Editor")
    return sha, name, descriptor.get("EngineAssociation", "")


def doctor(game, explicit):
    failed = False
    association = ""
    try:
        _, name, association = inspect(game)
        print(f"Proyecto C++ {name}.uproject. Asociación {association or 'manual'}")
        print(f"Prueba final {SMOKE}", "presente" if (game/SMOKE).is_file() else "pendiente")
    except (ValueError, OSError) as exc:
        failed = True
        print(exc)
    try:
        root, version = engine.discover(association, explicit)
        print(f"UE {version} en {root}")
    except (ValueError, OSError) as exc:
        failed = True
        print(exc)
    for warning in engine.toolchain():
        print(f"Aviso. {warning}")
    return int(failed)


def sync(game, clone, sha):
    check(clone.resolve() == clone and clone.parent == game.parent/"_worktrees"
          and re.fullmatch(re.escape(game.name)+r"-[2-5]", clone.name), f"Clon de turno inválido {clone}")
    if not clone.exists():
        git(game.parent, "clone", "--no-hardlinks", "--", str(game), str(clone))
    check((clone/".git").is_dir() and Path(git(clone, "remote", "get-url", "origin")).resolve() == game,
          f"Origen del clon inesperado en {clone}")
    check(not git(clone, "status", "--porcelain"), f"Cambios en {clone}. Revísalos antes de seguir")
    git(game, "cat-file", "-e", git(clone, "rev-parse", "HEAD"))
    git(clone, "fetch", "--quiet", "--no-tags", str(game), sha)
    git(clone, "checkout", "--quiet", "--no-overwrite-ignore", "--detach", sha)
    check(git(clone, "rev-parse", "HEAD") == sha, "El clon no está en la revisión solicitada")


def batch(path, *args):
    # The first word after /c has no spaces. The working directory is the UE batch folder.
    check(path.name in {"Build.bat", "RunUAT.bat"}, "Archivo por lotes inesperado")
    check(not any(re.search(r'[%!^&|<>()"\r\n]', str(s)) for s in (path, *args)),
          "Usa rutas simples para los .bat, sin metacaracteres de cmd.exe")
    cmd = Path(os.environ.get("SystemRoot", "C:/Windows"))/"System32/cmd.exe"
    return [cmd, "/d", "/v:off", "/c", path.name, *args]


class Runner:
    def __init__(self, game, lane=None, preview=False):
        self.game, self.lane, self.preview = game, lane, preview

    def run(self, args, folder, seconds):
        print(f"[{folder}] {subprocess.list2cmdline(list(map(str, args)))}", flush=True)
        if self.preview:
            return
        import hidden
        import turn
        code = hidden.run(args, cwd=folder, seconds=seconds, lane=self.lane,
                          stop=lambda: turn.playing(self.game.parent), unreal=True)
        if code == hidden.STOPPED:
            raise SystemExit(code)
        check(code == 0, f"{args[0]} terminó con código {code}")


def profile_args(folder, log):
    return ["-unattended", "-nosound", "-nosplash", "-nopause", "-NoSteam",
            f"-UserDir={folder}", f"-abslog={log}"]


def report_ok(report):
    result = engine.read(report/"index.json")
    tests = result.get("tests")
    check(isinstance(tests, list) and tests, f"No se ejecutó ninguna prueba. Revisa {report}")
    check(all(isinstance(t, dict) and t.get("state") == "Success" for t in tests)
          and not any(result.get(key, 0) for key in ("failed", "inProcess", "notRun")),
          f"Pruebas fallidas o incompletas en {report}")
    print(f"{len(tests)} pruebas superadas")


def build(runner, root, clone, name, kind, output, logs, tests):
    build_bat, uat, editor = engine.paths(root)
    project = clone/(name+".uproject")
    runner.run(batch(build_bat, name+"Editor", "Win64", "Development", f"-Project={project}",
                     "-WaitMutex", "-NoHotReloadFromIDE"), build_bat.parent, 7200)
    if kind == "suite":
        report = logs/"Report"
        runner.run([editor, project, "-NullRHI", "-NoLiveCoding", *profile_args(logs/"User", logs/"suite.log"),
                    f"-ExecCmds=Automation RunTests {tests};Quit", f"-ReportExportPath={report}"], clone, 3600)
        if not runner.preview:
            report_ok(report)
    elif kind != "compile":
        runner.run(batch(uat, "BuildCookRun", f"-project={project}", "-noP4", "-unattended", "-utf8output",
                         "-platform=Win64", "-clientconfig=Development", "-build", "-cook", "-stage",
                         "-pak", "-package", "-archive", f"-archivedirectory={output}"), uat.parent, 14400)


def playtest_config(game, sha):
    config = json.loads(git(game, "show", f"{sha}:{SMOKE}").lstrip("\ufeff"))
    check(isinstance(config, dict) and config.get("protocol") == 1, f"Se necesita protocol 1 en {SMOKE}")
    seconds = config.get("seconds", 180)
    check(type(seconds) is int and 10 <= seconds <= 900, f"Revisa seconds en {SMOKE}")
    return seconds


def smoke(runner, player, name, logs, version, seconds, previous=None):
    """A new profile for this run, with a separate throw-away copy of the previous test save."""
    exe = player/name/"Binaries/Win64"/(name+".exe")
    current = logs/"Profile/Saved/SaveGames/Smoke.sav"
    for step in (["new", "continue", "previous"] if previous else ["new", "continue"]):
        profile = logs/("Earlier" if step == "previous" else "Profile")
        log = logs/f"{step}.log"
        if not runner.preview:
            check(exe.is_file(), f"Falta {exe}")
            profile.mkdir(exist_ok=(step == "continue"))
            if step == "previous":
                dest = profile/"Saved/SaveGames/Smoke.sav"
                dest.parent.mkdir(parents=True)
                shutil.copyfile(previous, dest)
        runner.run([exe, *profile_args(profile, log), "-RenderOffscreen", "-windowed", "-ResX=1280", "-ResY=800",
                    f"-UEProjectSmoke={step}", f"-UEExpectedVersion={version}", f"-UEProfile={profile}"],
                   exe.parent, seconds)
        if runner.preview:
            continue
        text = log.read_text("utf-8-sig", errors="replace")
        check(f"UE_SMOKE_OK {step} {version}" in text and not BAD_LOG.search(text), f"Revisa {log}")
        if step != "previous":
            check(current.is_file() and current.resolve() == current and current.stat().st_size, f"Falta {current}")
    return current


@contextmanager
def stamped(clone, version):
    """Edit only our loaned clone and restore the exact original bytes, including BOM and CRLF."""
    if not version:
        yield
        return
    path = clone/"Config/DefaultGame.ini"
    check(path.resolve() == path, f"Enlace inesperado {path}")
    before = path.read_bytes() if path.exists() else None
    content = (before or b"").decode("utf-8-sig")
    section = "[/Script/EngineSettings.GeneralProjectSettings]"
    newline = "\r\n" if "\r\n" in content else "\n"
    lines = content.splitlines()
    group = False
    found = False
    for i, line in enumerate(lines):
        if line.strip().startswith("["):
            group = line.strip().casefold() == section.casefold()
        elif group and re.match(r"\s*ProjectVersion\s*=", line, re.I):
            lines[i] = f"ProjectVersion={version}"
            found = True
    if not found:
        lines.extend(["", section, f"ProjectVersion={version}"])
    encoded = (newline.join(lines)+newline).encode("utf-8-sig" if (before or b"").startswith(b"\xef\xbb\xbf") else "utf-8")
    path.write_bytes(encoded)
    try:
        yield
    finally:
        check(path.read_bytes() == encoded, f"Unreal modificó {path}. Revisa el clon")
        if before is None:
            path.unlink()
        else:
            path.write_bytes(before)


def next_number(data, kind):
    counter = data/"version.txt"
    check(counter.resolve() == counter, f"Enlace inesperado {counter}")
    used = [int(p.name) for p in (data/"Builds").glob("[0-9][0-9][0-9][0-9]")]
    value = max([0, *used, int(counter.read_text()) if counter.is_file() else 0])+STEPS[kind]
    check(value <= 9999, "Se agotaron las versiones hasta 0.9999")
    return value


def previous_save(data):
    marker = data/"Builds/latest/BUILD.json"
    if not marker.is_file():
        return None
    number = engine.read(marker).get("number")
    check(isinstance(number, str) and re.fullmatch(r"\d{4}", number), f"Número inválido en {marker}")
    return data/"Playtest"/(number+".sav")


def publisher():
    path = Path(__file__).resolve().parents[1]/"assets/publish_windows.py"
    spec = importlib.util.spec_from_file_location("publish_windows", path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@contextmanager
def exclusive(data):
    lock = data/".delivery.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError(f"Otra entrega activa. Comprueba {lock}") from None
    try:
        yield
    finally:
        lock.rmdir()


def run(args):
    game = args.game.resolve()
    data = game.with_name(game.name+"-data")
    builds = data/"Builds"
    if args.ref == "doctor":
        return doctor(game, args.engine)
    check(game.is_dir() and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", game.name), "Indica la raíz del juego")
    for path in (data, builds, data/"Logs", data/"Playtest", game.with_name(game.name+"-wiki")):
        check(path.resolve() == path, f"Enlace inesperado {path}")
    if args.install is not None:
        check(1 <= args.install <= 9999, "Número de versión inválido")
        number = f"{args.install:04d}"
        fixture = data/"Playtest"/(number+".sav")
        check(fixture.is_file() and fixture.stat().st_size, f"Falta el guardado de prueba {fixture}")
        if args.dry_run:
            print(f"Restauraría {builds/number} en {builds/'latest'}")
            return 0
        with exclusive(data):
            return publisher().publish(game, args.install)
    sha, name, association = inspect(game, args.ref)
    try:
        root, version = engine.discover(association, args.engine)
    except ValueError as exc:
        if not args.dry_run or args.engine or os.environ.get("UE_ROOT"):
            raise
        print(f"Aviso. {exc}")
        root, version = Path("UE_ROOT"), "simulado"
    print(f"{name} @ {sha[:12]}, UE {version}")
    tests = args.tests or name
    check(re.fullmatch(r"[A-Za-z0-9_.]+", tests), "Filtro de pruebas inválido")
    release = args.kind in STEPS
    seconds = 180
    if release:
        try:
            config = engine.read(game.with_name(game.name+"-wiki")/"config.json")
            check(config.get("slug") == game.name and config.get("name") == name, "La wiki no coincide con el proyecto")
            seconds = playtest_config(game, sha)
        except (ValueError, OSError) as exc:
            if not args.dry_run:
                raise
            print(f"Aviso. Entrega bloqueada, revisa config.json y {SMOKE}. {exc}")
    if args.dry_run:
        clone = game.parent/"_worktrees"/(args.clone or game.name+"-2")
        preview = Runner(game, preview=True)
        logs, output = data/"Logs/RUN", builds/".staging-RUN"
        build(preview, root, clone, name, args.kind, output, logs, tests)
        if release:
            version = f"0.{next_number(data, args.kind):04d}"
            smoke(preview, output/"Windows", name, logs, version, seconds, previous_save(data))
            print(f"Tras la prueba se entregaría {version} en {builds/'latest'}")
        return 0

    check(os.name == "nt", "Win64 requiere Windows")
    import turn
    data.mkdir(exist_ok=True)
    (data/"Logs").mkdir(exist_ok=True)
    with exclusive(data) if release else nullcontext():
        logs = Path(tempfile.mkdtemp(prefix=sha[:8]+"-", dir=data/"Logs"))
        print(f"Registro {logs}")
        with turn.hold(game, f"{args.kind} {logs.name}", args.clone) as (clone, lane):
            sync(game, clone, sha)
            version = None
            if release:
                previous = previous_save(data)
                if previous:
                    check(previous.resolve() == previous and previous.is_file() and previous.stat().st_size,
                          f"Falta la partida de prueba anterior {previous}")
                number = next_number(data, args.kind)
                version = f"0.{number:04d}"
                (data/"version.txt").write_text(f"{number}\n", encoding="ascii")
            output = builds/(".staging-"+logs.name)
            if args.kind not in ("compile", "suite"):
                output.mkdir(parents=True)
                print(f"Preparación {output}")
            runner = Runner(game, lane)
            with stamped(clone, version):
                build(runner, root, clone, name, args.kind, output, logs, tests)
            check(not git(clone, "status", "--porcelain"), f"Unreal dejó cambios en {clone}. Revísalos")
            if args.kind in ("compile", "suite"):
                return 0
            player = output/"Windows"
            check((player/(name+".exe")).is_file(), f"Falta el ejecutable bajo {player}")
            if not release:
                print(f"Paquete local sin probar en {player}")
                return 0
            save = smoke(runner, player, name, logs, version, seconds, previous)
            (data/"Playtest").mkdir(exist_ok=True)
            with (data/"Playtest"/f"{number:04d}.sav").open("xb") as dest:
                dest.write(save.read_bytes())
        code = publisher().publish(game, number, sha[:12], player, version=version)
        if not code:
            print(f"Versión {version} en {builds/'latest'/(name+'.exe')}")
            shutil.rmtree(output)
        return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("ref", nargs="?", help="doctor, main o una revisión Git")
    parser.add_argument("kind", nargs="?", choices=["compile", "package", "suite", *STEPS])
    parser.add_argument("--engine", type=Path, help="Carpeta que contiene Engine/")
    parser.add_argument("--tests", help="Prefijo de pruebas Automation para suite")
    parser.add_argument("--clone", help="Clon del turno, por ejemplo my-game-2")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar órdenes sin reservar turno ni escribir")
    parser.add_argument("--install", type=int, help="Volver a activar una entrega local verificada")
    args = parser.parse_args(argv)
    if args.install is not None:
        if args.ref or args.kind:
            parser.error("--install solo necesita la ruta del juego y el número")
    elif not args.ref or (args.ref == "doctor") == bool(args.kind):
        parser.error("Indica doctor o una revisión y compile, package, suite, feature o fix")
    try:
        return run(args)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Error. {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
