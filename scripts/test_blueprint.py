"""Validate successful starts, wrong maps and load failures without launching UE."""
from pathlib import Path
import tempfile
import unittest

import check_blueprint


class MapChecks(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.log = Path(t.name)/"map.log"
        self.level = "/Game/Test/Map"
        self.line = "LogWorld: Bringing World /Game/Test/Map.Map up for play\n"
        self.log.write_text(self.line, "utf8")

    def test_ok(self):
        check_blueprint.validate(self.log, self.level)

    def test_wrong_map(self):
        with self.assertRaises(ValueError):
            check_blueprint.validate(self.log, self.level+"2")

    def test_error(self):
        self.log.write_text(self.line + "LogLoad: Error: Blueprint load failed\n", "utf8")
        with self.assertRaises(ValueError):
            check_blueprint.validate(self.log, self.level)


if __name__ == "__main__":
    unittest.main()
