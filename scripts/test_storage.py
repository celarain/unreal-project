"""Storage checks use only temporary local Git repositories."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

STORAGE = Path(__file__).resolve().parents[1]/"assets/storage.py"


class StorageTests(unittest.TestCase):
    def setUp(self):
        env = tempfile.TemporaryDirectory()
        self.addCleanup(env.cleanup)
        self.root = Path(env.name).resolve()
        self.game = self.root/"sample"
        self.data = self.root/"sample-data"
        self.wiki = self.root/"sample-wiki"
        self.data.mkdir()
        self.wiki.mkdir()
        (self.wiki/"config.json").write_text(json.dumps(dict(slug=self.game.name)))
        self.clone = self.root/"_worktrees/sample-2"
        for path in (self.game, self.clone):
            subprocess.run(["git","init","-q",str(path)],check=True)
        subprocess.run(["git","remote","add","origin",str(self.game)],check=True,cwd=self.clone)
        self.log = self.clone/"Saved/Logs/old.log"
        self.log.parent.mkdir(parents=True)
        self.log.write_text("test")
        os.utime(self.log, (1, 1))

    def cmd(self, action, *options):
        return subprocess.check_output([sys.executable,"-B",STORAGE,action,"--game",self.game,*options],text=True)

    def test_inventory_and_preview(self):
        self.assertIn("bytes", self.cmd("audit"))
        self.assertIn("old.log", self.cmd("clean"))
        self.assertTrue(self.log.exists())

    def test_preserve_tracked_and_owned(self):
        (self.clone/".git/unreal-owner").touch()
        self.assertEqual(self.cmd("clean","--apply"), "")
        self.assertTrue(self.log.exists())

    def test_quarantine_only_old_logs(self):
        save = self.log.with_suffix(".sav")
        save.write_text("keep")
        current = self.log.with_name("new.log")
        current.write_text("current")
        self.cmd("clean","--apply")
        self.assertFalse(self.log.exists())
        self.assertEqual(next(self.data.rglob("old.log")).read_text(),"test")
        self.assertTrue(current.exists() and save.exists())


if __name__ == "__main__":
    unittest.main()
