import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOADER = importlib.machinery.SourceFileLoader(
    "claude_settings_sync", str(ROOT / "bin" / "claude-settings-sync")
)
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
MODULE = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(MODULE)

TRACKED = {
    "permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash", "mcp__*"]},
    "hooks": {"Notification": [{"matcher": "", "hooks": [{"type": "command", "command": "notify"}]}]},
    "editorMode": "vim",
}

# What Claude Code and installed tools leave in the live file.
LIVE = {
    "permissions": {"allow": ["Bash"], "defaultMode": "default"},
    "hooks": {
        "Notification": [{"matcher": "", "hooks": [{"type": "command", "command": "old"}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": "rex session-start"}]}],
    },
    "modelSettings": {"claude-opus-5-5": {"effortLevel": "xhigh"}},
}


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.merged = MODULE.merge(LIVE, TRACKED)

    def test_tracked_values_win(self):
        self.assertEqual(self.merged["permissions"], TRACKED["permissions"])
        self.assertEqual(self.merged["hooks"]["Notification"], TRACKED["hooks"]["Notification"])
        self.assertEqual(self.merged["editorMode"], "vim")

    def test_keeps_what_claude_and_tools_own(self):
        self.assertEqual(self.merged["hooks"]["SessionStart"], LIVE["hooks"]["SessionStart"])
        self.assertEqual(self.merged["modelSettings"], LIVE["modelSettings"])

    def test_is_idempotent(self):
        self.assertEqual(MODULE.merge(self.merged, TRACKED), self.merged)

    def test_does_not_modify_its_inputs(self):
        self.assertEqual(LIVE["permissions"]["defaultMode"], "default")


class MainTests(unittest.TestCase):
    def run_main(self, tracked, live):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = MODULE.main(["claude-settings-sync", str(tracked), str(live)])
        return code, out.getvalue(), err.getvalue()

    def test_writes_only_on_a_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracked = Path(tmp) / "tracked.json"
            live = Path(tmp) / "settings.json"
            tracked.write_text(json.dumps(TRACKED))
            live.write_text(json.dumps(LIVE))
            live.chmod(0o400)

            code, out, _ = self.run_main(tracked, live)
            self.assertEqual(code, 0)
            self.assertIn("updated", out)
            self.assertEqual(json.loads(live.read_text()), MODULE.merge(LIVE, TRACKED))
            self.assertEqual(live.stat().st_mode & 0o777, 0o600)

            code, out, _ = self.run_main(tracked, live)
            self.assertEqual((code, out), (0, ""))

    def test_replaces_a_leftover_symlink_with_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracked = Path(tmp) / "tracked.json"
            live = Path(tmp) / "settings.json"
            tracked.write_text(json.dumps(TRACKED))
            os.symlink(tracked, live)

            code, _, _ = self.run_main(tracked, live)
            self.assertEqual(code, 0)
            self.assertFalse(live.is_symlink())
            self.assertEqual(json.loads(live.read_text()), TRACKED)
            self.assertEqual(json.loads(tracked.read_text()), TRACKED)

    def test_leaves_invalid_json_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracked = Path(tmp) / "tracked.json"
            live = Path(tmp) / "settings.json"
            tracked.write_text(json.dumps(TRACKED))
            live.write_text("{ not json")

            code, _, err = self.run_main(tracked, live)
            self.assertEqual(code, 1)
            self.assertIn("left alone", err)
            self.assertEqual(live.read_text(), "{ not json")


if __name__ == "__main__":
    unittest.main()
