import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "claude-statusline"
NOW = 1_800_000_000


def load(home):
    """The script as a module, with HOME pointing at a test folder."""
    os.environ["HOME"] = str(home)
    loader = importlib.machinery.SourceFileLoader("claude_statusline", str(SCRIPT))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


def sample(**changes):
    data = {
        "model": {"display_name": "Opus 5.5"},
        "effort": {"level": "xhigh"},
        "context_window": {"used_percentage": 23.4},
        "rate_limits": {
            "five_hour": {"used_percentage": 41, "resets_at": NOW + 72 * 60},
            "seven_day": {"used_percentage": 64, "resets_at": NOW + 3 * 86400 + 4 * 3600},
        },
        "workspace": {"current_dir": "/nowhere/app"},
        "pr": {"number": 12, "url": "https://example.com/pr/12", "review_state": "approved"},
    }
    data.update(changes)
    return data


class StatuslineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(os.path.realpath(self.tmp.name))
        (self.home / ".claude").mkdir()
        self.saved = {k: os.environ.get(k) for k in ("HOME", "CLAUDE_CONFIG_DIR")}
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.m = load(self.home)

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.tmp.cleanup()

    def plain(self, data, width=500):
        return self.m.ANSI.sub("", self.m.render(data, now=NOW, width=width))

    def test_shows_every_part_in_order(self):
        (self.home / ".claude-main").symlink_to(self.home / ".claude")
        line = self.plain(sample())
        self.assertEqual(line.split(" · "), [
            "main", "Opus 5.5 xhigh", "ctx █▏    23%", "5h █▋ │ 41% 1h12m",
            "week █████▏   64% 3d4h", "app", "PR #12"])

    def test_account_follows_the_session_folder(self):
        work = self.home / ".claude-work"
        work.mkdir()
        (self.home / ".claude-main").symlink_to(self.home / ".claude")
        self.assertTrue(self.plain(sample()).startswith("main · "))
        os.environ["CLAUDE_CONFIG_DIR"] = str(work)
        self.assertTrue(self.plain(sample()).startswith("work · "))

    def test_bars_fill_in_eighths_and_mark_an_even_pace(self):
        strip = self.m.ANSI.sub
        self.assertEqual(strip("", self.m.bar(50, 4, self.m.GREEN)), "██  ")
        self.assertEqual(strip("", self.m.bar(12.5, 1, self.m.GREEN)), "▏")
        self.assertEqual(strip("", self.m.bar(0, 4, self.m.GREEN, tick=0.6)), "  │ ")
        self.assertEqual(strip("", self.m.bar(100, 3, self.m.GREEN, tick=0.5)), "███")

    def test_colour_follows_pace_through_the_window(self):
        green, yellow, red = self.m.GREEN, self.m.YELLOW, self.m.RED
        self.assertEqual(self.m.severity(30, 0.5), green)    # well within pace
        self.assertEqual(self.m.severity(50, 0.5), yellow)   # runs out about at the reset
        self.assertEqual(self.m.severity(40, 0.2), red)      # would run out by mid-window
        self.assertEqual(self.m.severity(40, 0.05), green)   # too early for pace to mean much
        self.assertEqual(self.m.severity(92, 0.99), red)     # nearly used up regardless

    def test_reset_times(self):
        self.assertEqual([self.m.until(s) for s in (5, 59 * 60, 3700, 11 * 3600, 2 * 86400 + 5 * 3600)],
                         ["1m", "59m", "1h01m", "11h", "2d5h"])

    def test_last_known_limits_fill_in_until_the_first_reply(self):
        self.plain(sample())  # seen once, so remembered for this account
        later = sample()
        del later["rate_limits"]
        line = self.plain(later)
        self.assertIn("week █████▏   64% 3d4h", line)
        self.assertIn(self.m.fg(self.m.FAINT) + "64%", self.m.render(later, now=NOW, width=500))
        # Gone once the window has reset.
        expired = self.m.ANSI.sub("", self.m.render(later, now=NOW + 8 * 86400, width=500))
        self.assertNotIn("week", expired)

    def test_limits_are_remembered_per_account(self):
        self.plain(sample())
        other = self.home / ".claude-other"
        other.mkdir()
        os.environ["CLAUDE_CONFIG_DIR"] = str(other)
        bare = sample()
        del bare["rate_limits"]
        self.assertNotIn("week", self.plain(bare))

    def test_narrow_terminals_drop_parts_but_keep_the_week(self):
        (self.home / ".claude-main").symlink_to(self.home / ".claude")
        full = self.plain(sample())
        self.assertEqual(self.plain(sample(), width=len(full)), full)
        self.assertNotIn("PR", self.plain(sample(), width=len(full) - 1))
        narrow = self.plain(sample(), width=30)
        self.assertEqual(narrow, "main · week █████▏   64% 3d4h")
        self.assertEqual(self.plain(sample(), width=5), "week █████▏   64% 3d4h")

    def test_git_branch_from_head_and_worktrees(self):
        repo = self.home / "repo"
        (repo / ".git").mkdir(parents=True)
        (repo / ".git" / "HEAD").write_text("ref: refs/heads/feature/x\n")
        (repo / "src").mkdir()
        self.assertEqual(self.m.git_branch(repo / "src"), "feature/x")
        (repo / ".git" / "HEAD").write_text("0123456789abcdef\n")
        self.assertEqual(self.m.git_branch(repo), "0123456")
        tree = self.home / "tree"
        tree.mkdir()
        (self.home / "gitdirs" / "tree").mkdir(parents=True)
        (self.home / "gitdirs" / "tree" / "HEAD").write_text("ref: refs/heads/wt\n")
        (tree / ".git").write_text(f"gitdir: {self.home / 'gitdirs' / 'tree'}\n")
        self.assertEqual(self.m.git_branch(tree), "wt")
        self.assertIsNone(self.m.git_branch(self.home))

    def test_pull_request_is_a_link(self):
        text = self.m.render(sample(), now=NOW, width=500)
        self.assertIn("\033]8;;https://example.com/pr/12\033\\", text)

    def test_absent_and_null_fields_and_bad_input(self):
        minimal = {"model": {"display_name": "Sonnet"}, "context_window": {"used_percentage": None}}
        self.assertEqual(self.plain(minimal), "Sonnet")
        for stdin in ("", "not json", "[]"):
            done = subprocess.run([sys.executable, str(SCRIPT)], input=stdin, capture_output=True, text=True,
                                  env={"HOME": str(self.home), "PATH": "/usr/bin:/bin"})
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(done.stdout.strip())

    def test_runs_as_a_command_and_keeps_its_input(self):
        done = subprocess.run([str(SCRIPT)], input=json.dumps(sample()), capture_output=True, text=True,
                              env={"HOME": str(self.home), "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin",
                                   "CLAUDE_STATUSLINE_WIDTH": "500"})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Opus 5.5", done.stdout)
        saved = json.loads((self.home / ".cache" / "claude-statusline" / "last-input.json").read_text())
        self.assertEqual(saved["model"]["display_name"], "Opus 5.5")


if __name__ == "__main__":
    unittest.main()
