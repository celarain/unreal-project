"""Offline workspace tests. All repositories are disposable, with private Git settings."""
from base64 import b64decode
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("project.py").resolve()


class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="UE workspace ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.game = self.root/"ember-isle"
        self.wiki = self.root/"ember-isle-wiki"
        self.data = self.root/"ember-isle-data"
        self.card = self.root/"_worktrees/ember-isle/v0001"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
                        PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")

    def cli(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-B", SCRIPT, *args], cwd=self.root, env=self.env,
                                capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, not fail, result.stdout+result.stderr)
        return result.stderr if fail else result.stdout

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Local Test", "-c", "user.email=test@example.invalid",
                                        "-C", self.game, *args], cwd=self.root, env=self.env, encoding="utf-8",
                                       stderr=subprocess.STDOUT).strip()

    def create(self, *args, fail=False):
        return self.cli("create", "ember-isle", "--root", self.root, "--brief", "Explorar el volcán", *args, fail=fail)

    def checkout(self):
        self.create("--concept-only", "--language", "es")
        (self.game/"Conceptos").mkdir()
        (self.game/"Conceptos/notebook.txt").write_text("untouched", encoding="utf8")
        (self.game/".gitattributes").write_text("*.png binary\n", encoding="utf8")
        self.git("add", "--", "AGENTS.md", "CLAUDE.md", ".gitattributes", "Conceptos", ".claude")
        self.git("commit", "-m", "0001 Concept")
        self.git("worktree", "add", "-b", "card/0001", self.card, "main")

    def test_preflight(self):
        self.create(fail=True)
        self.create("--concept-only", "--engine-version", "5.5", fail=True)
        self.create("--engine-version", "5.x", fail=True)
        self.create("--engine-version", "5.5", "--name", "../Oops", fail=True)
        self.create("--engine-version", "5.5", "--name", "Core", fail=True)
        self.create("--concept-only", "--tagline", "missing cover", fail=True)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_fresh_project(self):
        self.create("--engine-version", "5.5", "--name", "EmberRidge")
        meta = json.loads(self.cli("handoff", self.game))
        self.assertEqual(meta["name"], "EmberRidge")
        self.assertEqual(meta["identity"], "pending")
        self.assertEqual(meta["phase"], "unreal")
        self.assertEqual(meta["engine_version"], "5.5")
        descriptor = json.loads((self.game/"EmberRidge.uproject").read_text("utf8"))
        self.assertEqual(descriptor["Modules"][0]["Name"], "EmberRidge")
        for path in ["Config/DefaultEngine.ini", "Config/DefaultGame.ini", "Source/EmberRidge.Target.cs",
                     "Source/EmberRidgeEditor.Target.cs", "Source/EmberRidge/EmberRidge.Build.cs",
                     "Source/EmberRidge/EmberRidge.cpp", "Content/.gitkeep"]:
            self.assertTrue((self.game/path).is_file(), path)
            self.assertNotIn("__NAME__", (self.game/path).read_text("utf8"))
        for path in ("Saved", "Intermediate", "DerivedDataCache", "Binaries"):
            self.assertTrue(self.git("check-ignore", path+"/temp"))
        self.assertTrue((self.wiki/"docs/Decisions.md").is_file())
        self.assertTrue((self.wiki/".git").is_dir())
        self.assertFalse(any("unity-project" in p.read_text("utf8") for p in (self.wiki/"docs").rglob("*.md")))
        self.assertTrue((self.data/"Captures/0001").is_dir())
        self.assertFalse((self.data/".git").exists())
        self.assertEqual(self.git("remote"), "")
        self.create("--concept-only", fail=True)

    def test_concept_wiki_and_identity(self):
        pixel = self.root/"pixel.png"
        pixel.write_bytes(b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
        self.create("--concept-only", "--language", "es", "--concept", pixel, "--tagline", "Isla de lava")
        self.assertTrue((self.wiki/"docs/Decisiones.md").is_file())
        self.assertTrue((self.wiki/"site/journal/index.html").is_file())
        self.assertIn("unreal-project", (self.game/"AGENTS.md").read_text("utf8"))
        cards = json.loads((self.wiki/"cards.json").read_text("utf8"))
        self.assertEqual(cards["cards"][0]["quotes"], ["Explorar el volcán"])
        self.assertEqual(cards["cards"][0]["state"], "doing")
        self.data.rename(self.root/"isolated-data")
        meta = json.loads(self.cli("handoff", self.game))
        self.assertEqual(meta["identity"], "ready")
        self.assertFalse(meta["data_exists"])
        self.assertEqual(meta["phase"], "concept")
        self.assertIsNone(meta["uproject"])
        self.assertIn("concept", self.cli("status", self.game))
        self.assertFalse(self.data.exists())
        self.assertFalse((self.game/"Source").exists())
        identity = json.loads((self.wiki/"identity.json").read_text("utf8"))
        (self.wiki/identity["image"]).write_bytes(b"damaged")
        self.assertEqual(json.loads(self.cli("handoff", self.game))["identity"], "invalid")

    def test_scaffold_only_in_active_card_and_preserve_wiki(self):
        self.checkout()
        self.data.rename(self.root/"isolated-data")
        args = ("--engine-version", "5.6")
        self.cli("scaffold", self.game, *args, fail=True)
        self.git("-C", self.card, "branch", "-m", "card/0002")
        self.cli("scaffold", self.card, *args, fail=True)
        self.git("-C", self.card, "branch", "-m", "card/0001")
        cards = self.wiki/"cards.json"
        current = cards.read_bytes()
        cards.write_bytes(current.replace(b'"doing"', b'"waiting"'))
        self.cli("scaffold", self.card, *args, fail=True)
        cards.write_bytes(current)
        wiki_before = {p: p.read_bytes() for p in self.wiki.rglob("*") if p.is_file()}
        meta = json.loads(self.cli("scaffold", self.card, *args))
        self.assertEqual(meta["game"], str(self.game))
        self.assertTrue(meta["data_exists"])
        self.assertTrue((self.data/"Builds").is_dir())
        self.assertEqual(meta["uproject"], str(self.card/"EmberIsle.uproject"))
        self.assertEqual(meta["engine_version"], "5.6")
        self.assertIn("EmberIsle.uproject", self.cli("status", self.card))
        self.assertEqual((self.card/"Conceptos/notebook.txt").read_text("utf8"), "untouched")
        self.assertEqual((self.card/".gitattributes").read_text("utf8"), "*.png binary\n")
        self.assertFalse(list(self.game.glob("*.uproject")))
        self.assertEqual(wiki_before, {p: p.read_bytes() for p in self.wiki.rglob("*") if p.is_file()})
        self.cli("scaffold", self.card, *args, fail=True)

    def test_conflict_detected_before_writes(self):
        self.checkout()
        source = self.card/"Source/EmberIsle/EmberIsle.cpp"
        source.parent.mkdir(parents=True)
        source.write_text("existing work", encoding="utf8")
        self.cli("scaffold", self.card, "--engine-version", "5.5", fail=True)
        self.assertEqual(source.read_text("utf8"), "existing work")
        self.assertFalse((self.card/"Config").exists())
        self.assertFalse((self.card/".gitignore").exists())
        self.assertFalse(list(self.card.glob("*.uproject")))


if __name__ == "__main__":
    unittest.main()
