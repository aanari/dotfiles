import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "private-dotfiles"
IDENTITY = {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com",
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}

LINKS = """\
# path in the repo     where it goes
mail/rules.txt         ~/.config/mail/rules.txt
chat/config.toml       ~/.config/chat/config.toml   copy
"""


class PrivateDotfilesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(os.path.realpath(self.tmp.name))
        self.home = root / "home"
        self.home.mkdir()
        self.remote = root / "remote.git"
        self.checkout = self.home / ".dotfiles-private"
        self.env = {"HOME": str(self.home), "PATH": "/usr/bin:/bin", **IDENTITY,
                    "PRIVATE_DOTFILES_REPO": str(self.remote)}
        self.git("init", "-q", "--bare", "-b", "main", str(self.remote))
        seed = root / "seed"
        self.git("clone", "-q", str(self.remote), str(seed))
        (seed / "links").write_text(LINKS)
        (seed / "mail").mkdir()
        (seed / "mail" / "rules.txt").write_text("rule one\n")
        (seed / "chat").mkdir()
        (seed / "chat" / "config.toml").write_text("[workspace]\n")
        self.git("-C", str(seed), "add", "-A")
        self.git("-C", str(seed), "commit", "-q", "-m", "seed")
        self.git("-C", str(seed), "push", "-q", "origin", "main")
        self.seed = seed

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        done = subprocess.run(["git", *args], capture_output=True, text=True, env={**os.environ, **IDENTITY})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def run_tool(self, *args, **env):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              env={**self.env, **env})

    def remote_log(self):
        return self.git("--git-dir", str(self.remote), "log", "--format=%s", "main").split("\n")

    def test_clones_links_and_copies(self):
        result = self.run_tool()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(oct(self.checkout.stat().st_mode & 0o777), "0o700")
        rules = self.home / ".config" / "mail" / "rules.txt"
        self.assertEqual(os.readlink(rules), str(self.checkout / "mail" / "rules.txt"))
        chat = self.home / ".config" / "chat" / "config.toml"
        self.assertFalse(chat.is_symlink())
        self.assertEqual(chat.read_text(), "[workspace]\n")
        self.assertEqual(oct(chat.stat().st_mode & 0o777), "0o600")
        self.assertEqual(self.run_tool().stdout, "")  # nothing left to do

    def test_an_edit_in_place_is_saved_and_pushed(self):
        self.run_tool()
        rules = self.home / ".config" / "mail" / "rules.txt"
        with open(rules, "a") as out:
            out.write("rule two\n")
        self.assertIn("M mail/rules.txt", self.run_tool("status").stdout)
        result = self.run_tool("save", "Add rule two")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("saved and pushed", result.stdout)
        self.assertEqual(self.remote_log()[0], "Add rule two")
        self.assertIn("nothing to save", self.run_tool("save").stdout)

    def test_a_save_that_could_not_push_is_pushed_by_the_next(self):
        self.run_tool()
        (self.checkout / "mail" / "rules.txt").write_text("offline edit\n")
        broken = str(self.home / "unreachable.git")
        self.git("-C", str(self.checkout), "remote", "set-url", "--push", "origin", broken)
        failed = self.run_tool("save", "Offline edit")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("could not push", failed.stderr)
        self.git("-C", str(self.checkout), "remote", "set-url", "--push", "origin", str(self.remote))
        again = self.run_tool("save")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("saved and pushed", again.stdout)
        self.assertEqual(self.remote_log()[0], "Offline edit")

    def test_a_file_an_app_renamed_over_the_link_is_taken_in(self):
        self.run_tool()
        rules = self.home / ".config" / "mail" / "rules.txt"
        rules.unlink()
        rules.write_text("rewritten by the app\n")
        result = self.run_tool()
        self.assertIn("took ~/.config/mail/rules.txt into the checkout", result.stdout)
        self.assertTrue(rules.is_symlink())
        self.assertEqual((self.checkout / "mail" / "rules.txt").read_text(), "rewritten by the app\n")

    def test_copy_files_flow_back_into_the_checkout(self):
        self.run_tool()
        chat = self.home / ".config" / "chat" / "config.toml"
        chat.write_text("[workspace]\nname = 'x'\n")
        self.assertIn("took ~/.config/chat/config.toml", self.run_tool().stdout)
        self.assertEqual((self.checkout / "chat" / "config.toml").read_text(), "[workspace]\nname = 'x'\n")

    def test_an_existing_file_is_adopted_on_first_run(self):
        rules = self.home / ".config" / "mail" / "rules.txt"
        rules.parent.mkdir(parents=True)
        rules.write_text("local rules\n")
        self.run_tool()
        self.assertTrue(rules.is_symlink())
        self.assertEqual(rules.read_text(), "local rules\n")
        self.assertIn("M mail/rules.txt", self.run_tool("status").stdout)

    def test_pulls_changes_made_elsewhere_even_with_local_edits(self):
        self.run_tool()
        (self.checkout / "chat" / "config.toml").write_text("[workspace]\nlocal = 1\n")
        (self.seed / "mail" / "rules.txt").write_text("rule from the other Mac\n")
        self.git("-C", str(self.seed), "commit", "-qam", "elsewhere")
        self.git("-C", str(self.seed), "push", "-q")
        self.run_tool()
        self.assertEqual((self.home / ".config" / "mail" / "rules.txt").read_text(), "rule from the other Mac\n")

    def test_unreachable_remote_changes_nothing(self):
        result = self.run_tool(PRIVATE_DOTFILES_REPO=str(self.home / "missing.git"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("could not clone", result.stdout)
        self.assertFalse(self.checkout.exists())
        self.assertFalse((self.home / ".config").exists())

    def test_never_writes_through_a_linked_folder(self):
        elsewhere = self.home / "build" / "mail"
        elsewhere.mkdir(parents=True)
        (elsewhere / "rules.txt").write_text("fresh's copy\n")
        (self.home / ".config").mkdir()
        (self.home / ".config" / "mail").symlink_to(elsewhere)
        result = self.run_tool()
        self.assertEqual(result.returncode, 1)
        self.assertIn("~/.config/mail is a link to", result.stderr)
        self.assertEqual((elsewhere / "rules.txt").read_text(), "fresh's copy\n")
        # The other entry is still placed.
        self.assertTrue((self.home / ".config" / "chat" / "config.toml").is_file())
        # Once that link is dead (fresh stopped building it), a real folder replaces it.
        (self.home / "build" / "mail" / "rules.txt").unlink()
        elsewhere.rmdir()
        self.assertEqual(self.run_tool().returncode, 0)
        self.assertTrue((self.home / ".config" / "mail" / "rules.txt").is_symlink())

    def test_rejects_destinations_outside_home(self):
        (self.seed / "links").write_text("mail/rules.txt  /etc/rules.txt\n")
        self.git("-C", str(self.seed), "commit", "-qam", "bad")
        self.git("-C", str(self.seed), "push", "-q")
        result = self.run_tool()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not inside your home folder", result.stderr)


if __name__ == "__main__":
    unittest.main()
