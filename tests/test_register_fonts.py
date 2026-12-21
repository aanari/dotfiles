import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "register-fonts"


class RegisterFontsTest(unittest.TestCase):
    """The folder and the once-only logic, with a stand-in for swift (which does the registering)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(os.path.realpath(self.tmp.name))
        self.fonts = self.home / "Library" / "Fonts"
        self.bin = self.home / "fakebin"
        self.bin.mkdir()
        self.log = self.home / "swift.log"
        self.swift_exit = self.home / "swift.exit"
        (self.bin / "swift").write_text(
            f'#!/bin/bash\necho "$1" >> "{self.log}"\ngrep -q CTFontManagerRegisterFontsForURL "$1" || exit 9\n'
            f'exit "$(cat "{self.swift_exit}" 2>/dev/null || echo 0)"\n')
        (self.bin / "swift").chmod(0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args, swift=True):
        path = (f"{self.bin}:" if swift else "") + "/usr/bin:/bin"
        return subprocess.run([str(SCRIPT), *args], capture_output=True, text=True,
                              env={"HOME": str(self.home), "PATH": path, "TMPDIR": str(self.home)})

    def runs(self):
        return len(self.log.read_text().splitlines()) if self.log.exists() else 0

    def add_font(self, name="A.ttf", content="font"):
        self.fonts.mkdir(parents=True, exist_ok=True)
        (self.fonts / name).write_text(content)

    def test_nothing_to_do_without_fonts(self):
        self.assertEqual(self.run_tool().returncode, 0)
        self.fonts.mkdir(parents=True)
        (self.fonts / "notes.txt").write_text("not a font")
        self.assertEqual(self.run_tool().returncode, 0)
        self.assertEqual(self.runs(), 0)

    def test_if_changed_registers_once_until_the_fonts_change(self):
        self.add_font()
        self.assertEqual(self.run_tool("--if-changed").returncode, 0)
        self.assertEqual(self.run_tool("--if-changed").returncode, 0)
        self.assertEqual(self.runs(), 1)
        self.add_font("B.otf")
        self.assertEqual(self.run_tool("--if-changed").returncode, 0)
        self.assertEqual(self.runs(), 2)
        self.assertEqual(self.run_tool().returncode, 0)
        self.assertEqual(self.runs(), 3, "without --if-changed it always checks")

    def test_a_failure_is_reported_and_tried_again_next_time(self):
        self.add_font()
        self.swift_exit.write_text("1")
        self.assertEqual(self.run_tool("--if-changed").returncode, 1)
        self.swift_exit.write_text("0")
        self.assertEqual(self.run_tool("--if-changed").returncode, 0)
        self.assertEqual(self.runs(), 2)

    def test_without_swift_it_says_so(self):
        self.add_font()
        result = self.run_tool(swift=False)
        if subprocess.run(["/usr/bin/which", "swift"], capture_output=True, env={"PATH": "/usr/bin:/bin"}).returncode == 0:
            self.skipTest("this Mac has swift in /usr/bin")
        self.assertEqual(result.returncode, 1)
        self.assertIn("swift is missing", result.stderr)


if __name__ == "__main__":
    unittest.main()
