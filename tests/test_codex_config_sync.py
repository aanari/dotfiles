import importlib.machinery
import importlib.util
import os
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOADER = importlib.machinery.SourceFileLoader(
    "codex_config_sync", str(ROOT / "bin" / "codex-config-sync")
)
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
MODULE = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(MODULE)

TRACKED = """\
# Default Codex settings.
model = "gpt-5.6"
notify = ["agent-notify", "Codex"]

[projects."/Users/me/.dotfiles"]
trust_level = "trusted"

[tui]
theme = "github"
# Comment inside the section.
terminal_title = ["thread-title"]

[features]
memories = true

[skills]
config = [
  { path = "/skills/goal-definer", enabled = true },
]

# Comment that leads into the next section.
[model_providers.local]
name = "local"
base_url = "http://127.0.0.1:8787/v1"
"""


class SyncTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.tracked = Path(self.dir.name) / "tracked.toml"
        self.live = Path(self.dir.name) / "codex" / "config.toml"
        self.live.parent.mkdir()
        self.tracked.write_text(TRACKED)

    def sync(self):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = MODULE.main(["codex-config-sync", str(self.tracked), str(self.live)])
        return code, out.getvalue(), err.getvalue()

    def synced_with(self, live_text):
        self.live.write_text(live_text)
        code, _, err = self.sync()
        self.assertEqual(code, 0, err)
        text = self.live.read_text()
        self.assertEqual(tomllib.loads(text), MODULE.merge(tomllib.loads(live_text), tomllib.loads(TRACKED)))
        # A second run must find nothing to do.
        self.assertEqual(self.sync(), (0, "", ""))
        return text


class CopyTests(SyncTestCase):
    def test_missing_live_file_gets_the_tracked_text(self):
        code, out, _ = self.sync()
        self.assertEqual(code, 0)
        self.assertIn("updated", out)
        self.assertEqual(self.live.read_text(), TRACKED)
        self.assertEqual(self.live.stat().st_mode & 0o777, 0o600)

    def test_identical_live_file_is_not_rewritten(self):
        self.live.write_text(TRACKED)
        os.chmod(self.live, 0o644)
        before = self.live.stat().st_mtime_ns
        self.assertEqual(self.sync(), (0, "", ""))
        self.assertEqual(self.live.stat().st_mtime_ns, before)

    def test_fresh_symlink_becomes_a_writable_file(self):
        build = Path(self.dir.name) / "build-copy.toml"
        build.write_text(TRACKED)
        os.chmod(build, 0o400)
        self.live.symlink_to(build)
        code, out, _ = self.sync()
        self.assertEqual(code, 0)
        self.assertFalse(self.live.is_symlink())
        self.assertEqual(self.live.read_text(), TRACKED)
        self.assertEqual(self.live.stat().st_mode & 0o777, 0o600)

    def test_dangling_symlink_is_replaced(self):
        self.live.symlink_to(Path(self.dir.name) / "gone.toml")
        code, _, _ = self.sync()
        self.assertEqual(code, 0)
        self.assertFalse(self.live.is_symlink())
        self.assertEqual(self.live.read_text(), TRACKED)

    def test_keeps_a_real_files_mode(self):
        self.live.write_text(TRACKED + "\n[notice]\nhide = true\n")
        os.chmod(self.live, 0o644)
        self.sync()
        self.assertEqual(self.live.stat().st_mode & 0o777, 0o644)


class MergeTests(SyncTestCase):
    def test_tracked_values_win(self):
        text = self.synced_with(TRACKED.replace('model = "gpt-5.6"', 'model = "other"'))
        self.assertEqual(text, TRACKED)

    def test_keeps_comments_and_layout(self):
        text = self.synced_with(TRACKED + '\n[projects."/new"]\ntrust_level = "trusted"\n')
        self.assertTrue(text.startswith(TRACKED.rstrip("\n")))
        self.assertIn("# Comment that leads into the next section.\n[model_providers.local]", text)

    def test_new_project_is_appended_as_its_own_table(self):
        text = self.synced_with(TRACKED + '\n[projects."/Users/me/new"]\ntrust_level = "trusted"\n')
        self.assertIn('[projects."/Users/me/new"]\ntrust_level = "trusted"', text)
        self.assertIn("Kept from the live file", text)

    def test_key_added_to_a_tracked_table_goes_inside_it(self):
        live = TRACKED.replace("memories = true\n", "memories = true\nhooks = true\n")
        text = self.synced_with(live)
        self.assertIn("[features]\nmemories = true\nhooks = true\n", text)
        self.assertNotIn("Kept from the live file", text)

    def test_key_added_after_a_multiline_array(self):
        live = TRACKED.replace("[skills]\n", "[skills]\nbundled = false\n")
        text = self.synced_with(live)
        self.assertIn("]\nbundled = false\n", text)

    def test_root_key_goes_before_the_first_table(self):
        live = 'personality = "pragmatic"\n' + TRACKED
        text = self.synced_with(live)
        root = text.split("[projects.", 1)[0]
        self.assertIn('personality = "pragmatic"', root)

    def test_new_nested_tables(self):
        live = TRACKED + (
            '\n[mcp_servers.docs]\ncommand = "npx"\nargs = ["-y", "docs-mcp"]\n'
            '\n[mcp_servers.docs.env]\nTOKEN_VAR = "DOCS_TOKEN"\n'
            '\n[notice.model_migrations]\n"gpt-5.5" = "gpt-5.6"\n'
        )
        text = self.synced_with(live)
        self.assertIn("[mcp_servers.docs]", text)
        self.assertIn("[mcp_servers.docs.env]", text)
        self.assertNotIn("[mcp_servers]\n", text)
        self.assertIn('[notice.model_migrations]\n"gpt-5.5" = "gpt-5.6"', text)

    def test_key_under_an_implicit_parent_table(self):
        live = TRACKED.replace('[projects."/Users/me/.dotfiles"]', '[projects]\ncount = 1\n\n[projects."/Users/me/.dotfiles"]')
        self.synced_with(live)

    def test_tracked_dotted_keys(self):
        tracked = TRACKED.replace('theme = "github"', 'theme = "github"\nstatus.show = true')
        self.tracked.write_text(tracked)
        live = tracked.replace("status.show = true", "status.show = true\nstatus.items = [1]")
        self.live.write_text(live)
        code, _, err = self.sync()
        self.assertEqual(code, 0, err)
        merged = tomllib.loads(self.live.read_text())
        self.assertEqual(merged["tui"]["status"], {"show": True, "items": [1]})

    def test_array_of_tables(self):
        live = TRACKED + '\n[[hooks.session_start]]\ncommand = "a"\n\n[[hooks.session_start]]\ncommand = "b"\n'
        text = self.synced_with(live)
        self.assertEqual(text.count("[[hooks.session_start]]"), 2)

    def test_awkward_strings_round_trip(self):
        value = 'quote " back \\ newline \n tab \t unicode é ☃ control \x01'
        live = TRACKED + "\n[notice]\n" + f"note = {MODULE.toml_value(value)}\n" + '"odd key.with dot" = 1\n'
        text = self.synced_with(live)
        self.assertEqual(tomllib.loads(text)["notice"]["note"], value)


class RefusalTests(SyncTestCase):
    def test_invalid_live_file_is_left_alone(self):
        self.live.write_text("model = \n")
        code, out, err = self.sync()
        self.assertEqual(code, 1)
        self.assertIn("not valid TOML", err)
        self.assertEqual(out, "")
        self.assertEqual(self.live.read_text(), "model = \n")

    def test_unmergeable_result_is_left_alone(self):
        # An inline table cannot gain keys from outside it.
        tracked = TRACKED + "\n[inline]\nx = { a = 1 }\n"
        self.tracked.write_text(tracked)
        live = tracked.replace("x = { a = 1 }", "x = { a = 1, b = { c = 2 } }")
        self.live.write_text(live)
        code, _, err = self.sync()
        self.assertEqual(code, 1)
        self.assertIn("left alone", err)
        self.assertEqual(self.live.read_text(), live)


if __name__ == "__main__":
    unittest.main()
