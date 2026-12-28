"""Inventory a local workspace. Optionally quarantine old clone logs after review."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time


def plain(path):
    if not path.exists() or path.is_symlink() or path.resolve() != path:
        return False
    return not getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT


def measure(path):
    if not plain(path):
        return 0
    size = 0
    for folder, dirs, names in os.walk(path, followlinks=False):
        dirs[:] = [d for d in dirs if plain(Path(folder)/d)]
        for name in names:
            try:
                f = Path(folder)/name
                if not f.is_symlink():
                    size += f.stat().st_size
            except FileNotFoundError:
                continue
    return size


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=["audit", "clean"])
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    game = args.game.absolute()
    parent = game.parent
    wiki = parent/(game.name+"-wiki")
    data = parent/(game.name+"-data")
    clones = [parent/"_worktrees"/f"{game.name}-{i}" for i in range(2, 6)]
    if not plain(game) or not plain(wiki) or not (game/".git").is_dir():
        parser.error("Use a primary game checkout with its wiki")
    if json.loads((wiki/"config.json").read_text("utf-8-sig"))["slug"] != game.name:
        parser.error("Game and wiki do not match")
    if args.days < 1 or (args.apply and args.action != "clean"):
        parser.error("Use clean with a positive age to quarantine logs")
    if args.action == "audit":
        for path in [game, wiki, data, *clones]:
            if plain(path):
                print(path, measure(path), "bytes")
        print("Free", shutil.disk_usage(game).free, "bytes")
        return
    if args.apply and (not plain(data) or (data/".git").exists()):
        parser.error("Expected the existing local data folder")
    cutoff = time.time() - 86400 * args.days
    stamp = datetime.now().strftime("Logs-%Y%m%d-%H%M%S-%f")
    for clone in clones:
        logs = clone/"Saved/Logs"
        if not plain(clone) or not plain(clone/".git") or not (clone/".git").is_dir() or not plain(logs):
            continue
        if any((clone/p).exists() for p in (".git/unreal-owner", ".delivery.lock", ".git/index.lock")):
            continue
        def git(*args):
            return subprocess.check_output(["git", "-C", str(clone), *args], text=True).strip()
        if Path(git("remote", "get-url", "origin")).resolve() != game or git("ls-files", "Saved/Logs"):
            continue
        dest = data/stamp/clone.name
        for file in logs.glob("*.log"):
            if not plain(file) or not file.is_file() or file.stat().st_mtime >= cutoff:
                continue
            print("Quarantine" if args.apply else "Would move", file)
            if args.apply:
                dest.mkdir(parents=True, exist_ok=True)
                if not plain(dest) or (dest/file.name).exists() or not plain(file):
                    raise ValueError("Unexpected path")
                file.rename(dest/file.name)


if __name__ == "__main__":
    main()
