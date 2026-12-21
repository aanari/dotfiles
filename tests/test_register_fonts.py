import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "register-fonts"


class RegisterFontsTest(unittest.TestCase):
    """Against the real font system, with files that are not fonts: macOS refuses them."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(os.path.realpath(self.tmp.name))
        self.fonts = self.home / "Library" / "Fonts"
        self.stamp = self.home / ".cache" / "register-fonts" / "stamp"

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args):
        # CFFIXED_USER_HOME: what NSHomeDirectory answers, so the real ~/Library/Fonts is not touched.
        return subprocess.run([str(SCRIPT), *args], capture_output=True, text=True,
                              env={"HOME": str(self.home), "CFFIXED_USER_HOME": str(self.home),
                                   "PATH": "/usr/bin:/bin"})

    def add_font(self, name="A.ttf", content="not really a font"):
        self.fonts.mkdir(parents=True, exist_ok=True)
        (self.fonts / name).write_text(content)

    def test_nothing_to_do_without_fonts(self):
        self.assertEqual(self.run_tool().returncode, 0)
        self.fonts.mkdir(parents=True)
        (self.fonts / "notes.txt").write_text("not a font")
        result = self.run_tool()
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        self.assertFalse(self.stamp.exists())

    def test_a_file_macos_refuses_is_reported_and_tried_again_next_time(self):
        self.add_font("Broken.ttf")
        for _ in range(2):
            result = self.run_tool("--if-changed")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("would not register Broken.ttf", result.stderr)
        self.assertFalse(self.stamp.exists(), "no stamp, so the next run tries again")

    def test_if_changed_skips_the_font_system_until_the_folder_changes(self):
        self.add_font("Broken.ttf")
        self.stamp.parent.mkdir(parents=True)
        # A stamp that matches the folder: nothing is asked of macOS, so the broken file goes unnoticed.
        made = subprocess.run(["/bin/bash", "-c", "cd \"$0\" && /usr/bin/stat -f '%N %z %m' ./*.ttf ./*.otf ./*.ttc 2>/dev/null | sort",
                               str(self.fonts)], capture_output=True, text=True).stdout
        self.stamp.write_text(made)
        self.assertEqual(self.run_tool("--if-changed").returncode, 0)
        self.assertEqual(self.run_tool().returncode, 1, "without --if-changed it always checks")
        self.add_font("Other.otf")
        self.assertEqual(self.run_tool("--if-changed").returncode, 1, "the folder changed")


if __name__ == "__main__":
    unittest.main()
