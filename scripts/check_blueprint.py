"""Start a committed Blueprint game in an isolated Windows clone without graphics."""
import argparse
import json
from pathlib import Path
import re
import sys
import time

import engine
from deliver import Runner, check, exclusive, git, profile_args, sync


def validate(log, level):
    text = log.read_text("utf-8-sig", errors="replace")
    errors = [s for s in text.splitlines() if re.search(
        r"Fatal error:|: Error:|Failed to load /Game/|Can't find file for asset '/Game/", s, re.I)]
    check(not errors, "\n".join(errors[-8:]))
    check(any(level in l and ("Bringing World" in l or "LoadMap completed" in l)
              for l in text.splitlines()), f"No map load confirmation for {level}. Check {log}")
    check("Engine is initialized" in text or "Game Engine Initialized" in text or
          "Game engine initialized" in text or "Bringing World" in text, "Unable to verify engine startup")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("ref", help="Commit, tag or branch in the primary game repository")
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    game = args.game.resolve()
    check(Path(git(game, "rev-parse", "--show-toplevel")).resolve() == game and
          (game/".git").is_dir(), "Use the primary game checkout")
    sha = git(game, "rev-parse", "--verify", "--end-of-options", args.ref+"^{commit}")
    projects = [n for n in git(game, "ls-tree", "--name-only", sha).splitlines() if n.endswith(".uproject")]
    check(len(projects) == 1 and re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,47}\.uproject", projects[0]), "Check project name")
    project = projects[0]
    spec = json.loads(git(game, "show", f"{sha}:{project}").lstrip("\ufeff"))
    check(not spec.get("Modules"), "Use deliver.py for C++ projects")
    root, version = engine.discover(spec.get("EngineAssociation", ""), args.engine)
    config = git(game, "show", f"{sha}:Config/DefaultEngine.ini")
    match = re.search(r"(?m)^\s*GameDefaultMap\s*=\s*(/Game/[A-Za-z0-9_/]+)(?:\.[A-Za-z0-9_]+)?\s*$", config)
    check(match, "Expected GameDefaultMap=/Game/… in DefaultEngine.ini")
    level = match[1]
    git(game, "cat-file", "-e", f"{sha}:Content/{level[6:]}.umap")
    data = game.with_name(game.name+"-data")
    check(data.is_dir() and data.resolve() == data and (data/"Logs").resolve() == data/"Logs", "Check local storage")
    print(f"UE {version} | {project} | {sha} | {level}", flush=True)
    label = "Map-"+sha[:10]+"-"+str(time.time_ns())
    logs = data/"Logs"/label
    log = logs/"Startup.log"
    def launch(runner, clone):
        runner.run([engine.paths(root)[2], clone/project, "-game", "-nullrhi", "-NoP4",
                    "-NoLoadingScreen", "-NoSplash", "-NoCrashDialog", "-NoAutoLoadPackages",
                    "-NoAnalytics", "-ExecCmds=quit", *profile_args(logs/"Profile", log)], clone, 480)
    if args.dry_run:
        launch(Runner(game, preview=True), game.parent/"_worktrees"/(game.name+"-2"))
        return
    import turn
    with exclusive(data), turn.hold(game, label) as (clone, lane):
        sync(game, clone, sha)
        logs.mkdir(parents=True)
        launch(Runner(game, lane), clone)
        validate(log, level)
        print(f"Verified default map startup. No rendering, input or packaged build tested. Log: {log}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
