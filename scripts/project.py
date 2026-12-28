"""Create independent Unreal Engine 5 workspaces or inspect their current state."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import runpy
import socket
import subprocess
import sys
import uuid

ASSETS = Path(__file__).resolve().parents[1] / "assets"
WIKI_TOOLS = ("card.py", "wiki_server.py", "wiki.css", "wiki.js", "test_reviews.py",
              "landscape.svg", "identity.py", "clean_captures.py")


def validate_name(name):
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Za-z0-9]{0,47}", name)
            or re.fullmatch(r"con|aux|nul|prn|com\d|lpt\d", name, re.I)
            or name.lower() in {"core", "coreuobject", "engine", "unrealed", "unrealgame",
                               "unrealeditor", "unrealbuildtool", "system", "inputcore",
                               "modulerules", "targetrules", "target", "readonlytargetrules"}):
        raise SystemExit("Use a distinct PascalCase Unreal module name with up to 48 letters and digits.")
    return name


def engine_version(text):
    if not re.fullmatch(r"5\.(0|[1-9][0-9]?)", text):
        raise argparse.ArgumentTypeError("Specify the verified engine association as 5.N, for example 5.6.")
    return text


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip() + "\n")


def dump(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False))


def git(path, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(path), *args], encoding="utf8").strip()


def choose_port(root):
    reserved = set()
    for path in root.glob("*-wiki/config.json"):
        try:
            reserved.update(int(p) for p in re.findall(r'"port"\s*:\s*(\d+)', path.read_text("utf-8-sig")))
        except (OSError, UnicodeError):
            continue
    for port in range(8871, 10000):
        if port in reserved:
            continue
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit("No available wiki port")


def third_person_files(engine, name, version, guid):
    """Plan a local copy of Epic's installed Blueprint template, never bundle it in the skill."""
    root = engine.resolve()
    template = root/"Templates/TP_ThirdPersonBP"
    resources = root/"Templates/TemplateResources/High"

    def required(path):
        if not path.is_file() or path.resolve() != path:
            raise SystemExit(f"Missing or linked Unreal template file: {path}")
        return path.read_text("utf-8-sig")

    build = json.loads(required(root/"Engine/Build/Build.version"))
    installed = f"{build.get('MajorVersion')}.{build.get('MinorVersion')}"
    if installed != version:
        raise SystemExit(f"Installed engine {installed} does not match --engine-version {version}.")
    project = json.loads(required(template/"TP_ThirdPersonBP.uproject"))
    if not isinstance(project, dict) or not project.get("FileVersion") or project.get("Modules"):
        raise SystemExit("Expected the content-only TP_ThirdPersonBP descriptor.")
    project["EngineAssociation"] = version
    files = {name+".uproject": json.dumps(project, ensure_ascii=False, indent=2)}
    configs = ("DefaultEngine.ini", "DefaultGame.ini", "DefaultInput.ini", "DefaultEditor.ini")
    for filename in configs:
        config = required(template/"Config"/filename)
        # Shared packs are already mounted in Content. Do not trigger another import at startup.
        config = re.sub(r"(?ims)^[ \t]*\[StartupActions\][^\n]*\n.*?(?=^[ \t]*\[|\Z)", "", config)
        config = re.sub(r"(?im)^[ \t]*[+\-]?(?:InsertPack|bAddPacks|AddPacks)\s*=.*$", "", config)
        config = re.sub(r"(?i)TP_ThirdPersonBP", name, config)
        config = re.sub(r"(?im)^ProjectID\s*=.*$", "ProjectID="+guid, config)
        config = re.sub(r"(?im)^ProjectName\s*=.*$", "ProjectName="+name, config)
        if filename == "DefaultEngine.ini":
            match = re.search(r"(?im)^GameDefaultMap\s*=\s*(/Game/[A-Za-z0-9_/]+)", config)
            if not match:
                raise SystemExit("The installed template has no local game map.")
            game_map = match.group(1)
        if filename == "DefaultEditor.ini":
            config = re.sub(r"(?im)^SimpleMapName\s*=.*$", "SimpleMapName="+game_map, config)
        files["Config/"+filename] = config

    packs = [(template/"Content", Path("Content"))]
    for pack in ("Characters", "LevelPrototyping", "Input"):
        packs.append((resources/pack/"Content", Path("Content")/pack))
    for content, mount in packs:
        if not content.is_dir() or content.resolve() != content:
            raise SystemExit(f"Missing or linked template content: {content}")
        count = 0
        for path in sorted(content.rglob("*")):
            if path.resolve() != path or path.is_symlink():
                raise SystemExit(f"Linked template content: {path}")
            if not path.is_file() or path.suffix.lower() not in (".uasset", ".umap", ".ubulk", ".uexp"):
                continue
            rel = (mount/path.relative_to(content)).as_posix()
            if rel in files or path.stat().st_size == 0:
                raise SystemExit(f"Duplicate or empty template asset: {rel}")
            files[rel] = path
            count += 1
        if not count:
            raise SystemExit(f"Missing template assets in {content}.")
    if "Content/"+game_map[len("/Game/"):]+".umap" not in files:
        raise SystemExit("The default map is missing from the installed template.")
    return files


def ue_files(folder, name, version, third_person_template=None):
    """Preflight every destination before copying any file."""
    if list(folder.glob("*.uproject")) or (folder/"ProjectSettings/ProjectVersion.txt").exists():
        raise SystemExit("This folder already contains a game project. Inspect it before integrating.")
    templates = ASSETS/"ue5"
    tokens = {"__NAME__": validate_name(name), "__ENGINE__": version, "__GUID__": uuid.uuid4().hex.upper()}
    files = {}
    if third_person_template:
        files = third_person_files(third_person_template, name, version, tokens["__GUID__"])
    for path in sorted(templates.rglob("*.tpl")):
        rel = path.relative_to(templates).with_suffix("").as_posix().replace("__NAME__", name)
        if third_person_template and rel not in (".gitignore", ".gitattributes"):
            continue
        text = path.read_text("utf8")
        for token, value in tokens.items():
            text = text.replace(token, value)
        files[rel] = text
    if name+".uproject" not in files:
        raise SystemExit("Missing UE5 starter templates.")

    plan = {}
    for rel, value in files.items():
        dest = folder/rel
        if (not dest.is_relative_to(folder) or dest.resolve() != dest or dest.is_symlink()
                or dest in plan or ".git" in dest.relative_to(folder).parts):
            raise SystemExit(f"Unsafe or duplicate project path: {dest}")
        if rel == ".gitignore" and dest.is_file():
            for cache in ("Binaries", "DerivedDataCache", "Intermediate", "Saved"):
                if subprocess.run(["git", "-C", str(folder), "check-ignore", "-q", "--no-index",
                                   cache+"/example"]).returncode != 0:
                    raise SystemExit(f"Add /{cache}/ to your existing .gitignore first.")
            continue
        if rel == ".gitattributes" and dest.is_file():
            if dest.stat().st_nlink != 1:
                raise SystemExit(f"Cannot update linked attributes: {dest}")
            previous = dest.read_bytes()
            rules = previous.decode("utf-8-sig").splitlines()
            patterns = {line.split()[0] for line in rules if line.strip()}
            additions = [line for line in value.splitlines() if line.endswith(" binary")
                         and line.split()[0] not in patterns]
            if additions:
                # Preserve all prior bytes, including custom filters, line endings and the optional BOM.
                newline = b"\r\n" if b"\r\n" in previous else b"\n"
                prefix = newline if previous and not previous.endswith(b"\n") else b""
                plan[dest] = (previous, prefix+newline.join(row.encode() for row in additions)+newline)
            continue
        if os.path.lexists(dest) or any(p.exists() and not p.is_dir() for p in dest.parents):
            raise SystemExit(f"Cannot add {rel} without a conflict. No files written.")
        plan[dest] = value
    return plan


def apply_files(plan):
    """Create files exclusively. Only append absent binary patterns to existing attributes."""
    for dest, value in plan.items():
        if isinstance(value, tuple):
            previous, extra = value
            if (dest.name != ".gitattributes" or dest.resolve() != dest or dest.stat().st_nlink != 1
                    or dest.read_bytes() != previous):
                raise SystemExit(f"File changed while preparing the project: {dest}")
            with dest.open("ab") as stream:
                stream.write(extra)
        elif isinstance(value, Path):
            dest.parent.mkdir(parents=True, exist_ok=True)
            with value.open("rb") as source, dest.open("xb") as target:
                shutil.copyfileobj(source, target)
        else:
            write(dest, value)


def local_data(game, language, name, card):
    """Set up local output folders once. Existing data and queues stay intact."""
    data = game.with_name(game.name+"-data")
    queue = game.parent/("cola_editores_"+game.name+".txt")
    folders = [data, data/"Captures"/card, data/"Builds", data/"Logs"]
    for folder in folders:
        if (folder.resolve() != folder or folder.is_symlink() or
                (os.path.lexists(folder) and not folder.is_dir()) or (folder/".git").exists()):
            raise SystemExit(f"Check local storage path: {folder}")
    if os.path.lexists(queue) and (not queue.is_file() or queue.resolve() != queue):
        raise SystemExit(f"Check editor queue: {queue}")
    if not data.exists():
        data.mkdir()
        write(data/".gitignore", "*")
        storage = (
            "Carpeta local sin versionar. Builds/NNNN/ conserva el juego y el ZIP por tarjeta. "
            f"Abre Builds/latest/{name}.exe para jugar. Logs/ guarda registros. "
            "Captures/NNNN/ es temporal. Copia las pruebas útiles a la wiki con tools/card.py."
            if language == "es" else
            "Local storage outside version control. Builds/NNNN/ keeps each numbered game and ZIP. "
            f"Play Builds/latest/{name}.exe. Logs/ holds logs. "
            "Captures/NNNN/ is temporary. Copy selected evidence to the wiki with tools/card.py."
        )
        write(data/"README.md", "# "+name+"\n\n"+storage)
    for folder in folders[1:]:
        folder.mkdir(parents=True, exist_ok=True)
    if not queue.exists():
        queue.touch(exist_ok=False)


def create(args):
    slug = args.slug
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug) or len(slug)>48 or re.fullmatch(
            r"con|aux|nul|prn|com\d|lpt\d", slug):
        raise SystemExit("Use a short lowercase folder name starting with a letter, optionally hyphenated.")
    if not args.brief.strip():
        raise SystemExit("Provide the original game brief.")
    root = args.root.resolve()
    name = validate_name(args.name if args.name is not None else "".join(t.capitalize() for t in slug.split("-")))
    game, wiki, data = [root / (slug+s) for s in ("","-wiki","-data")]
    queue = root / ("cola_editores_"+slug+".txt")
    for p in [game, wiki, data, queue, root/"_worktrees"/slug, *list((root/"_worktrees").glob(slug+"-[0-9]*"))]:
        if os.path.lexists(p):
            raise SystemExit("Already exists. Inspect before resuming: "+str(p))
    if not shutil.which("git") or not importlib.util.find_spec("markdown"):
        raise SystemExit("Requires Git and Python Markdown.")
    if args.concept and not args.concept.is_file():
        raise SystemExit("Missing concept image")
    if args.tagline is not None and not args.concept:
        raise SystemExit("--tagline requires --concept")
    if args.concept:
        runpy.run_path(str(ASSETS/"identity.py"))["validate"](args.concept, args.tagline or slug, 72)
    if args.concept_only and args.third_person_template:
        raise SystemExit('--third-person-template requires --engine-version.')
    plan = {} if args.concept_only else ue_files(game, name, args.engine_version, args.third_person_template)
    port = choose_port(root)
    root.mkdir(parents=True, exist_ok=True)
    for repo in (game, wiki):
        repo.mkdir()
        git(repo,"init","-b","main")
    local_data(game, args.language, name, "0001")
    write(wiki/".gitattributes","img/** -text")
    write(wiki/".gitignore","site/\n__pycache__/\n*.lock\n*.tmp")
    for tool in WIKI_TOOLS:
        write(wiki/"tools"/tool,(ASSETS/tool).read_text("utf8"))
    dump(wiki/"config.json",{"name":name,"port":port,"slug":slug,"language":args.language})
    if args.claude_adapter:
        write(game/"CLAUDE.md", "@AGENTS.md")
        dump(game/".claude/launch.json", {"version":"0.0.1","configurations":[
            {"name":"wiki","runtimeExecutable":"python","runtimeArgs":["../"+slug+"-wiki/tools/wiki_server.py",str(port)],"port":port}]})
    docs = json.loads((ASSETS/f"wiki.{args.language}.json").read_text("utf8"))
    for rel, text in docs.items():
        text = text.replace("__SLUG__",slug).replace("__NAME__",name).replace("__PORT__",str(port))
        write((game if rel=="AGENTS.md" else wiki/"docs")/rel,text)
    if args.concept:
        subprocess.run([sys.executable, "-B", "tools/identity.py", "--concept", str(args.concept.resolve()),
                        "--tagline", args.tagline or name], cwd=wiki, check=True)
    title = "Set up and verify the project" if args.language == "en" else "Preparar y verificar el proyecto"
    subprocess.run([sys.executable,"-B","tools/card.py","new","--lane","motor","--state","doing",
                    "--title",title,"--quote",args.brief],cwd=wiki,check=True)
    apply_files(plan)
    subprocess.run([sys.executable, "-B", "tools/wiki_server.py", "--build"], cwd=wiki, check=True)
    handoff(game)


def workspace(folder):
    """Resolve the primary repo from a card or editor checkout without switching branches."""
    working = Path(os.path.abspath(folder))
    if not working.is_dir():
        raise SystemExit(f"Missing workspace: {working}")
    game = working
    if working.parent.parent.name == "_worktrees" and re.fullmatch(r"v\d{4}", working.name):
        game = working.parents[2]/working.parent.name
    elif working.parent.name == "_worktrees" and re.search(r"-\d+$", working.name):
        game = working.parents[1]/working.name.rsplit("-", 1)[0]
    return working, game, game.with_name(game.name+"-wiki"), game.with_name(game.name+"-data")


def context(game, wiki):
    for path in (game/"AGENTS.md", wiki/"config.json", wiki/"cards.json", wiki/"docs/ShipBoard.md"):
        if not path.is_file():
            raise SystemExit(f"Missing workspace file: {path}")
    config = json.loads((wiki/"config.json").read_text("utf-8-sig"))
    port = config.get("port")
    if config.get("slug") != game.name or type(port) is not int or not 1 <= port <= 65535:
        raise SystemExit("Check the project slug and local wiki port.")
    cards = json.loads((wiki/"cards.json").read_text("utf-8-sig"))["cards"]
    return config, cards


def scaffold(args):
    folder, game, wiki, _ = workspace(args.game)
    if (folder == game or not re.fullmatch(r"v\d{4}", folder.name) or not (folder/".git").is_file()
            or folder.resolve() != folder or game.resolve() != game or wiki.resolve() != wiki):
        raise SystemExit("Use the linked _worktrees/<slug>/vNNNN checkout of an active card.")
    number = folder.name[1:]
    common = Path(git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    if (common.resolve() != game/".git" or git(folder, "branch", "--show-current") != "card/"+number
            or Path(git(folder, "rev-parse", "--show-toplevel")).resolve() != folder):
        raise SystemExit("The worktree must belong to this game and match its card/NNNN branch.")
    config, cards = context(game, wiki)
    if not any(c["id"] == int(number) and c["state"] == "doing" for c in cards):
        raise SystemExit(f"Card {number} must be in progress.")
    if list(game.glob("*.uproject")) or (game/"ProjectSettings/ProjectVersion.txt").exists():
        raise SystemExit("The primary repository already contains a game project.")
    plan = ue_files(folder, config["name"], args.engine_version, args.third_person_template)
    local_data(game, config["language"], config["name"], number)
    apply_files(plan)
    handoff(folder)


def windows_release(wiki, data, config):
    """Report durable local files. Verification of the archive is a delivery step."""
    try:
        info = json.loads((wiki/"windows.json").read_text("utf-8-sig"))
    except (OSError, ValueError):
        return None
    revision = info.get("revision") if isinstance(info, dict) else None
    name = config.get("name")
    if not (isinstance(revision, str) and re.fullmatch(r"[a-f0-9]{7,40}", revision)
            and isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,47}", name)):
        return None
    stem = f"{name}-{revision}"
    folder = data / "Builds" / stem
    exe = folder / "Windows" / (name+".exe")
    archive = folder / (stem+"-Windows.zip")
    def available(path):
        return str(path) if path.is_file() and path.resolve() == path else None
    if "number" in info:
        number = info["number"]
        if not isinstance(number, str) or not re.fullmatch(r"[0-9]{4}", number) or number == "0000":
            return None
        folder = data / "Builds" / number
        latest = folder.parent / "latest"
        result = dict(number=number, revision=revision, archive=available(folder/(stem+"-Windows.zip")),
                      numbered=available(folder/(name+".exe")), player=None)
        try:
            origin = (latest/"FROM.txt").read_text("utf8").strip()
            marker = json.loads((latest/"BUILD.json").read_text("utf8"))
            if origin == str(folder) and all(marker[k] == info[k] for k in ("revision","number","sha256")):
                result["player"] = available(latest/(name+".exe"))
        except (OSError, KeyError, TypeError, ValueError):
            pass
        return result
    return {"revision": revision, "player": available(exe), "archive": available(archive)}


def active_card(card):
    return card["state"] in ("doing", "waiting", "queued") or (
        card["state"] == "review" and not card.get("seen"))


def identity_state(wiki):
    if not (wiki/"identity.json").is_file():
        return "pending"
    try:
        theme = json.loads((wiki/"identity.json").read_text("utf8"))
        if (not theme["tagline"].strip() or theme["style"] not in ("technical", "editorial", "rounded")
                or not 0 <= int(theme["focus"]) <= 100
                or not all(re.fullmatch(r"#[a-fA-F0-9]{6}", theme[k]) for k in ("sky", "accent"))):
            return "invalid"
        # Inspect the manifest and its image bytes only. No wiki script runs on status or handoff.
        files = [("image", "sha256", r"img/[a-zA-Z0-9_-]+\.(png|jpe?g|webp)")]
        if theme.get("icon"):
            files.append(("icon", "icon_sha256", r"img/[a-zA-Z0-9_-]+\.png"))
        for key, digest, pattern in files:
            if not re.fullmatch(pattern, theme[key], re.I):
                return "invalid"
            path = wiki/theme[key]
            if path.resolve() != path or hashlib.sha256(path.read_bytes()).hexdigest() != theme[digest]:
                return "invalid"
        return "ready"
    except (KeyError, OSError, TypeError, AttributeError, ValueError):
        return "invalid"


def engine_state(folder):
    projects = sorted(folder.glob("*.uproject"))
    if len(projects) > 1:
        raise SystemExit("Multiple .uproject files. Use the root of a single game.")
    if not projects:
        if (folder/"ProjectSettings/ProjectVersion.txt").exists():
            raise SystemExit("Existing project uses a different engine.")
        return {"phase": "concept", "uproject": None, "engine_version": None}
    project = projects[0]
    descriptor = json.loads(project.read_text("utf-8-sig"))
    if not isinstance(descriptor, dict):
        raise SystemExit(f"Invalid .uproject descriptor: {project}")
    return {"phase": "unreal", "uproject": str(project),
            "project_type": "cpp" if descriptor.get("Modules") else "blueprint",
            "engine_version": descriptor.get("EngineAssociation") or None}


def handoff(folder):
    """Emit local context for the host, including before the first engine commit."""
    working, game, wiki, data = workspace(folder)
    config, cards = context(game, wiki)
    port = config["port"]
    print(json.dumps({
        "game": str(game), "working": str(working), "wiki": str(wiki), "data": str(data),
        "data_exists": data.is_dir(), "port": port, "name": config.get("name"),
        "slug": game.name, "display_name": config.get("displayName", config.get("name")),
        **engine_state(working),
        "builds": str(data/"Builds"), "captures": str(data/"Captures"),
        "windows": windows_release(wiki, data, config), "identity": identity_state(wiki),
        "free_bytes": shutil.disk_usage(working).free,
        "wiki_url": f"http://127.0.0.1:{port}/", "language": config.get("language"),
        "board": str(wiki/"docs/ShipBoard.md"),
        "cards": [{k: c[k] for k in ("id", "state", "milestone", "lane")}
                  for c in cards if active_card(c)]
    }))


def status(folder):
    working, game, wiki, data = workspace(folder)
    print("Project", json.dumps(engine_state(working), ensure_ascii=False))
    for repo in dict.fromkeys((working, game, wiki)):
        if (repo/".git").exists():
            print(repo, git(repo, "status", "--short", "--branch")[:1600])
        else:
            print("Check repository:", repo)
    print("Local data" if data.is_dir() else "Missing data folder", data)
    print("Disk free (GB)", round(shutil.disk_usage(working).free / 1e9, 2))
    print("Wiki identity", identity_state(wiki))
    print("Builds", data/"Builds")
    print("Captures (temporary)", data/"Captures")
    if (wiki/"config.json").is_file():
        cfg = json.loads((wiki/"config.json").read_text("utf-8-sig"))
        release = windows_release(wiki, data, cfg)
        if release:
            print("Windows", json.dumps(release, ensure_ascii=False))
    for p in (wiki/"config.json", wiki/"docs/ShipBoard.md",
              game.parent/("cola_editores_"+game.name+".txt")):
        if p.is_file():
            text = p.read_text("utf-8-sig", errors="replace")
            print(p, text[-500:] if p.suffix == ".txt" else text[:1200])
    if (wiki/"cards.json").exists():
        for c in json.loads((wiki/"cards.json").read_text("utf-8-sig"))["cards"]:
            if active_card(c):
                print(c["id"], c["state"], c["lane"], c["title"])


if __name__ == "__main__":
    # PowerShell can redirect status output through a legacy code page.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    new = commands.add_parser("create")
    new.add_argument("slug")
    new.add_argument("--root",type=Path,required=True)
    new.add_argument("--name", help="PascalCase project/module name (default from slug)")
    phase = new.add_mutually_exclusive_group(required=True)
    phase.add_argument("--concept-only", action="store_true", help="Prepare the workspace without engine files")
    phase.add_argument("--engine-version", type=engine_version, metavar="5.N")
    add = commands.add_parser("scaffold", help="Add a UE5 starter in a concept game's card worktree")
    add.add_argument("game", type=Path, metavar="WORKTREE")
    add.add_argument("--engine-version", type=engine_version, required=True, metavar="5.N")
    for action in (new, add):
        action.add_argument("--third-person-template", type=Path, metavar="UE_ROOT",
                            help="Use the local TP_ThirdPersonBP template and its three High packs")
    new.add_argument("--language", choices=("en","es"), default="en", help="Wiki language (default: en)")
    new.add_argument("--brief",required=True)
    new.add_argument("--claude-adapter", action="store_true", help="Also generate an optional CLAUDE.md import and wiki launch configuration")
    new.add_argument("--concept", type=Path, help="Local concept image for the wiki")
    new.add_argument("--tagline", help="Short game premise for the wiki")
    for mode in ("storage", "clean"):
        disk = commands.add_parser(mode, help="Inspect or maintain local disk usage")
        disk.add_argument("game", type=Path)
        disk.add_argument("options", nargs=argparse.REMAINDER)
    commands.add_parser("status").add_argument("game",type=Path)
    commands.add_parser("handoff", help="Print local project and wiki context").add_argument("game", type=Path)
    args = parser.parse_args()
    if args.command=="create":
        create(args)
    elif args.command == "scaffold":
        scaffold(args)
    elif args.command in ("storage", "clean"):
        if any(opt.startswith("--g") for opt in args.options):
            parser.error("Use the explicit game path")
        cmd = "audit" if args.command=="storage" else "clean"
        subprocess.run([sys.executable, "-B", str(ASSETS/"storage.py"), cmd,
                        "--game", str(args.game.resolve()), *args.options], check=True)
    elif args.command=="handoff":
        handoff(args.game)
    else:
        status(args.game)
