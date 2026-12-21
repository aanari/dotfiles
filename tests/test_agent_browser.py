import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "agent-browser"


def load(home):
    """The script as a module, with HOME pointing at a test folder."""
    os.environ["HOME"] = str(home)
    loader = importlib.machinery.SourceFileLoader("agent_browser", str(SCRIPT))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class Done:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class AgentBrowserTest(unittest.TestCase):
    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in ("HOME", "AGENT_BROWSER_PORT", "AGENT_BROWSER_PROFILE")}
        os.environ.pop("AGENT_BROWSER_PORT", None)
        os.environ.pop("AGENT_BROWSER_PROFILE", None)
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(os.path.realpath(self.tmp.name))
        (self.home / ".claude").mkdir()
        (self.home / ".claude-me").symlink_to(self.home / ".claude")
        (self.home / ".claude-work").mkdir()
        self.browser = load(self.home)
        self.runs = []
        self.answers = []  # what the debugging port says, call by call; the last one repeats
        self.became = []
        self.which = {"claude": "/bin/claude", "chrome-devtools-mcp": "/bin/chrome-devtools-mcp"}
        self.browser.version = self.version
        self.browser.CHROME = __file__  # a file that exists
        # The script reaches these through the shared modules: put them back afterwards.
        for target, name, stand_in in (
                (self.browser.subprocess, "run", self.fake_run),
                (self.browser.time, "sleep", lambda seconds: None),
                (self.browser.shutil, "which", lambda name: self.which.get(name)),
                (self.browser.os, "execv", lambda path, argv: self.became.append((path, argv)))):
            patch = mock.patch.object(target, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.tmp.cleanup()

    def fake_run(self, argv, **options):
        self.runs.append((argv, options.get("env")))
        return Done()

    def version(self, timeout=1.0):
        answer = self.answers.pop(0) if len(self.answers) > 1 else (self.answers or [None])[0]
        return answer

    def test_start_leaves_a_running_browser_alone(self):
        self.answers = [{"Browser": "Chrome/1"}]
        self.assertTrue(self.browser.start())
        self.assertEqual(self.runs, [])

    def test_start_launches_its_own_chrome_without_a_window_or_the_keyboard(self):
        self.answers = [None, None, {"Browser": "Chrome/1"}]
        self.assertTrue(self.browser.start())
        (argv, _), = self.runs
        self.assertEqual(argv[:4], ["open", "-gjna", "Google Chrome", "--args"])
        profile = self.home / "Library" / "Application Support" / "Agent Browser"
        self.assertIn(f"--user-data-dir={profile}", argv)
        self.assertIn("--remote-debugging-port=9333", argv)
        self.assertIn("--no-startup-window", argv)
        self.assertTrue(profile.is_dir())

    def test_start_gives_up_when_the_port_never_answers(self):
        self.answers = [None]
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertFalse(self.browser.start(wait=0.05))
        self.assertIn("did not open port 9333", err.getvalue())

    def test_open_hands_the_url_to_the_running_browser(self):
        self.answers = [{"Browser": "Chrome/1"}]
        self.assertEqual(self.browser.cmd_open("https://example.com"), 0)
        (argv, _), = self.runs
        self.assertEqual(argv[:3], ["open", "-na", "Google Chrome"])
        self.assertEqual(argv[-1], "https://example.com")
        self.assertIn(f"--user-data-dir={self.home / 'Library' / 'Application Support' / 'Agent Browser'}", argv)
        self.assertNotIn("--no-startup-window", argv, "it would stop the running browser opening the URL")

    def test_mcp_starts_the_browser_then_becomes_the_server_and_prints_nothing(self):
        self.answers = [{"Browser": "Chrome/1"}]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.browser.cmd_mcp()
        (path, argv), = self.became
        self.assertEqual(path, "/bin/chrome-devtools-mcp")
        self.assertEqual(argv[1:3], ["--browserUrl", "http://127.0.0.1:9333"])
        self.assertIn("--backgroundNewPages", argv)
        self.assertIn("--no-usage-statistics", argv)
        self.assertEqual(out.getvalue(), "", "stdout is the protocol's")

    def test_mcp_without_the_server_installed_says_so_on_stderr(self):
        del self.which["chrome-devtools-mcp"]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(self.browser.cmd_mcp(), 1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("npm install -g chrome-devtools-mcp", err.getvalue())

    def test_install_adds_the_server_only_where_it_is_missing(self):
        command = [str(self.home / "bin" / "agent-browser"), "mcp"]
        (self.home / ".claude.json").write_text(json.dumps(
            {"mcpServers": {"agent-browser": {"command": command[0], "args": command[1:]}}}))
        (self.home / ".claude-work" / ".claude.json").write_text(json.dumps(
            {"mcpServers": {"agent-browser": {"command": "/old/path", "args": ["mcp"]}}}))
        (self.home / ".claude-new").mkdir()  # never signed in: Claude Code has written nothing yet
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.browser.cmd_install(), 0)
        work = str(self.home / ".claude-work")
        self.assertEqual([(argv[:3], env.get("CLAUDE_CONFIG_DIR")) for argv, env in self.runs],
                         [(["claude", "mcp", "remove"], work), (["claude", "mcp", "add"], work)])
        self.assertEqual(self.runs[1][0], ["claude", "mcp", "add", "--scope", "user", "agent-browser", "--", *command])
        self.assertIn("work: added the agent-browser MCP server", out.getvalue())

    def test_install_gives_antigravity_the_server_once(self):
        self.which["agy"] = "/bin/agy"
        del self.which["claude"]
        command = [str(self.home / "bin" / "agent-browser"), "mcp"]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.browser.cmd_install(), 0)
        self.assertEqual([argv for argv, _ in self.runs], [["agy", "mcp", "add", "agent-browser", *command]])
        self.assertIn("Antigravity: added", out.getvalue())
        servers = self.home / ".gemini" / "config" / "mcp_config.json"
        servers.parent.mkdir(parents=True)
        servers.write_text(json.dumps({"mcpServers": {"agent-browser": {"command": command[0], "args": command[1:]}}}))
        self.runs.clear()
        self.assertEqual(self.browser.cmd_install(), 0)
        self.assertEqual(self.runs, [], "already there")

    def test_install_adds_cua_driver_too_when_it_is_installed(self):
        self.which["cua-driver"] = "/opt/bin/cua-driver"
        self.which["agy"] = "/bin/agy"
        (self.home / ".claude.json").write_text("{}")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.browser.cmd_install(), 0)
        added = [argv for argv, _ in self.runs if "add" in argv]
        self.assertIn(["agy", "mcp", "add", "cua-driver", "/opt/bin/cua-driver", "mcp"], added)
        self.assertIn(["claude", "mcp", "add", "--scope", "user", "cua-driver", "--", "/opt/bin/cua-driver", "mcp"], added)
        self.assertEqual(len(added), 4, "the browser and the driver, for Antigravity and the one account")

    def test_install_does_nothing_without_claude(self):
        del self.which["claude"]
        (self.home / ".claude.json").write_text("{}")
        self.assertEqual(self.browser.cmd_install(), 0)
        self.assertEqual(self.runs, [])


if __name__ == "__main__":
    unittest.main()
