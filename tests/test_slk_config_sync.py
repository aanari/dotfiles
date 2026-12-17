import importlib.machinery
import importlib.util
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOADER = importlib.machinery.SourceFileLoader(
    "slk_config_sync", str(ROOT / "bin" / "slk-config-sync")
)
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
MODULE = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(MODULE)

TRACKED = '[appearance]\ntheme = "One Light"\n'

# What slk --add-workspace and a launch leave behind, plus settings the
# tracked file now owns.
LIVE = """[appearance]
theme = "nord"

# Infinite Idea Machine
[workspaces.example-team]
team_id = "T0AAAAAAAAA"
version_ts = "1700000000"

[[workspaces.example-team.suppress]]
author = "U0BBBBBBBBB"
note = "bot"

# acme
[workspaces."acme"]
team_id = "T0CCCCCCCCC"
sidebar_width = 30 # saved by ]
"""


class MergeTests(unittest.TestCase):
    def test_keeps_workspace_tables_and_their_comments(self):
        merged = MODULE.merge(TRACKED, LIVE)
        self.assertEqual(
            merged,
            TRACKED
            + "\n# Infinite Idea Machine\n"
            "[workspaces.example-team]\n"
            'team_id = "T0AAAAAAAAA"\n'
            'version_ts = "1700000000"\n'
            "\n"
            "[[workspaces.example-team.suppress]]\n"
            'author = "U0BBBBBBBBB"\n'
            'note = "bot"\n'
            "\n"
            "# acme\n"
            '[workspaces."acme"]\n'
            'team_id = "T0CCCCCCCCC"\n'
            "sidebar_width = 30 # saved by ]\n",
        )

    def test_drops_settings_the_tracked_file_owns(self):
        merged = MODULE.merge(TRACKED, LIVE)
        self.assertNotIn("nord", merged)

    def test_is_idempotent(self):
        once = MODULE.merge(TRACKED, LIVE)
        self.assertEqual(MODULE.merge(TRACKED, once), once)

    def test_no_live_file_gives_the_tracked_file(self):
        self.assertEqual(MODULE.merge(TRACKED, ""), TRACKED)

    def test_rejects_a_workspace_table_in_the_tracked_file(self):
        with self.assertRaises(ValueError):
            MODULE.merge(TRACKED + '[workspaces.acme]\norder = 1\n', LIVE)


class MainTests(unittest.TestCase):
    def test_writes_only_on_a_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracked = Path(tmp) / "tracked.toml"
            live = Path(tmp) / "slk" / "config.toml"
            tracked.write_text(TRACKED)
            live.parent.mkdir()
            live.write_text(LIVE)

            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(MODULE.main(["slk-config-sync", str(tracked), str(live)]), 0)
            self.assertIn("updated", out.getvalue())
            self.assertEqual(live.read_text(), MODULE.merge(TRACKED, LIVE))

            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(MODULE.main(["slk-config-sync", str(tracked), str(live)]), 0)
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(sorted(p.name for p in live.parent.iterdir()), ["config.toml"])


if __name__ == "__main__":
    unittest.main()
