"""Tiny, offline fixtures. All UE processes and the queue are simulated."""
from contextlib import contextmanager, redirect_stdout, redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import deliver
import engine


def write(path, content="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class TestDelivery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="UE tests ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.ue, self.game = self.root/"UE 5", self.root/"sample"
        self.data, self.wiki = self.root/"sample-data", self.root/"sample-wiki"
        self.slot = self.root/"_worktrees/sample-2"
        for path in engine.paths(self.ue):
            write(path)
        write(self.ue/"Engine/Build/Build.version", '{"MajorVersion":5,"MinorVersion":6}')
        write(self.game/"Sample.uproject", '{"EngineAssociation":"5.6"}')
        for file in ("Source/SampleEditor.Target.cs", "Source/Sample.Target.cs", ".gitignore"):
            write(self.game/file)
        write(self.game/"Config/DefaultGame.ini", "[/Script/EngineSettings.GeneralProjectSettings]\nProjectVersion=0.0\n")
        write(self.game/deliver.SMOKE, '{"protocol":1}')
        write(self.wiki/"config.json", '{"name":"Sample","slug":"sample"}')
        deliver.git(self.game, "init", "--quiet", "-b", "main")
        deliver.git(self.game, "add", ".")
        deliver.git(self.game, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")
        self.calls = []
        self.failure = None

    def execute(self, *args, expected=0):
        stream = StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            result = deliver.main([str(self.game), *args, "--engine", str(self.ue)])
        self.assertEqual(result, expected, stream.getvalue())
        return stream.getvalue()

    def test_engine(self):
        self.assertEqual(engine.discover("5.6", self.ue), (self.ue, "5.6"))
        with patch.object(engine.os, "environ", {"UE_ROOT": str(self.ue)}):
            self.assertEqual(engine.discover("5.6"), (self.ue, "5.6"))
        with self.assertRaisesRegex(ValueError, "no coincide"):
            engine.discover("5.7", self.ue)
        engine.paths(self.ue)[1].unlink()
        with self.assertRaisesRegex(ValueError, "RunUAT"):
            engine.discover("5.6", self.ue)

    def test_doctor_and_preview(self):
        self.assertIn("Sample.uproject", self.execute("doctor"))
        info = self.execute("main", "feature", "--dry-run")
        for text in ("Build.bat", "RunUAT.bat", "BuildCookRun", "-platform=Win64",
                     "UEProjectSmoke=new", "UEProjectSmoke=continue", "-UserDir=", "0.0010"):
            self.assertIn(text, info)
        self.assertNotIn("RunUAT", self.execute("main", "compile", "--dry-run"))
        self.assertIn("Automation RunTests Sample", self.execute("main", "suite", "--dry-run"))
        self.assertFalse(self.slot.parent.exists())
        self.assertFalse(self.data.exists())
        self.assertFalse((self.wiki/"windows.json").exists())
        self.execute("main", "suite", "--dry-run", "--tests", "A;Other", expected=1)
        with self.assertRaises(ValueError):
            deliver.batch(Path("Build.bat"), "bad&path")

    def test_stamp_restores_on_error(self):
        path = self.game/"Config/DefaultGame.ini"
        original = path.read_bytes()
        with self.assertRaises(RuntimeError):
            with deliver.stamped(self.game, "0.0010"):
                self.assertIn(b"ProjectVersion=0.0010", path.read_bytes())
                raise RuntimeError
        self.assertEqual(original, path.read_bytes())

    def test_automation_gate(self):
        for result in ([], [{"state":"Fail"}], [{"state":"NotRun"}]):
            write(self.root/"index.json", json.dumps({"tests":result}))
            with self.assertRaises(ValueError):
                deliver.report_ok(self.root)

    def test_dirty_clone_is_left_untouched(self):
        sha = deliver.git(self.game, "rev-parse", "HEAD")
        deliver.sync(self.game, self.slot, sha)
        path = self.slot/"my-notes.md"
        write(path, "keep me")
        with self.assertRaises(ValueError):
            deliver.sync(self.game, self.slot, sha)
        self.assertEqual(path.read_text(), "keep me")

    @contextmanager
    def hold(self, game, task, wanted):
        self.assertEqual(game, self.game)
        self.assertFalse(wanted)
        yield self.slot, 0

    def fake_run(self, args, cwd, seconds, lane, stop, unreal):
        self.assertTrue(unreal)
        self.assertEqual(lane, 0)
        strings = list(map(str, args))
        self.calls.append(strings)
        opt = lambda key: next(s.split("=", 1)[1] for s in strings if s.startswith("-"+key+"="))
        if "Build.bat" in strings:
            self.assertEqual(self.slot/"Sample.uproject", Path(opt("Project")))
        elif "RunUAT.bat" in strings:
            player = Path(opt("archivedirectory"))/"Windows"
            for key in ("Sample.exe", "Sample/Binaries/Win64/Sample.exe", "Sample/Content/Paks/Sample.pak"):
                write(player/key)
        elif Path(strings[0]).name == "UnrealEditor-Cmd.exe":
            write(Path(opt("ReportExportPath"))/"index.json", '{"tests":[{"state":"Success"}]}')
        else:
            profile, step = Path(opt("UserDir")), opt("UEProjectSmoke")
            self.assertTrue(profile.is_relative_to(self.data/"Logs"))
            self.assertEqual(opt("UEProfile"), str(profile))
            self.assertIn("-nosound", strings)
            save = profile/"Saved/SaveGames/Smoke.sav"
            if step == "new":
                self.assertFalse(save.exists())
                write(save, "new")
            else:
                self.assertTrue(save.is_file())
                write(save, step)
            content = f"UE_SMOKE_OK {step} {opt('UEExpectedVersion')}"
            if self.failure == step:
                content += "\nLogGame: Error: intentional failure"
            write(Path(opt("abslog")), content)
        return 0

    @unittest.skipUnless(os.name == "nt", "Win64")
    def test_local_handoff_and_recovery(self):
        import hidden
        import turn
        cmd = hidden.command_line(["editor.exe", "-ExecCmds=Automation RunTests Sample;Quit", "-UserDir=C:/UE tests"], unreal=True)
        self.assertIn('-ExecCmds="Automation RunTests Sample;Quit"', cmd)
        self.assertIn('-UserDir="C:/UE tests"', cmd)
        with patch.object(turn, "hold", self.hold), patch.object(hidden, "run", self.fake_run):
            self.execute("main", "compile")
            self.execute("main", "suite")
            self.execute("main", "package")
            latest = self.data/"Builds/latest"
            self.assertFalse(latest.exists())
            self.execute("main", "feature")
            old = engine.read(latest/"BUILD.json")
            self.assertEqual(old["version"], "0.0010")
            self.assertTrue((self.data/"Builds/0010"/("Sample-"+old["revision"]+"-Windows.zip")).is_file())
            self.assertEqual(engine.read(self.wiki/"windows.json"), old)
            self.failure = "previous"
            self.execute("main", "fix", expected=1)
            self.assertEqual(engine.read(latest/"BUILD.json"), old)
            self.assertEqual((self.data/"Playtest/0010.sav").read_text(), "continue")
            self.assertFalse((self.data/"Builds/0011").exists())
            self.failure = None
            self.execute("main", "fix")
            self.assertEqual(engine.read(latest/"BUILD.json")["number"], "0012")
            self.execute("--install", "10")
            self.assertEqual(engine.read(latest/"BUILD.json"), old)
            self.assertEqual(deliver.git(self.game, "status", "--porcelain"), "")
            self.assertEqual(deliver.git(self.slot, "status", "--porcelain"), "")
            self.assertFalse((self.data/".delivery.lock").exists())


if __name__ == "__main__":
    unittest.main()
