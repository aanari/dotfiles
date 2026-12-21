import hashlib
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
SCRIPT = ROOT / "bin" / "claude-as"
LOADER = importlib.machinery.SourceFileLoader("claude_as", str(SCRIPT))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
MODULE = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(MODULE)

# Stand-ins on PATH. The keychain is a JSON file of service -> secret.
FAKE_SECURITY = """\
#!/usr/bin/env python3
import json, os, sys
db = os.environ["FAKE_KEYCHAIN"]
items = json.load(open(db)) if os.path.exists(db) else {}
args = sys.argv[1:]
if args[:1] == ["find-generic-password"] and "-s" in args:
    service = args[args.index("-s") + 1]
    if service not in items:
        sys.exit(44)
    if "-w" in args:
        print(items[service])
    sys.exit(0)
sys.exit(1)
"""

# Logs every call. `auth login` signs the folder in as --email (or as
# FAKE_LOGIN_AS, to act out approving with the wrong account), writing the
# label and the keychain item the way Claude Code names them.
FAKE_CLAUDE = """\
#!/usr/bin/env python3
import hashlib, json, os, sys
folder = os.environ.get("CLAUDE_CONFIG_DIR")
with open(os.environ["FAKE_CLAUDE_LOG"], "a") as log:
    log.write(json.dumps({"argv": sys.argv[1:], "dir": folder,
                          "child": "CLAUDE_CODE_SESSION_ID" in os.environ}) + "\\n")
if sys.argv[1:3] == ["auth", "login"]:
    email = os.environ.get("FAKE_LOGIN_AS") or sys.argv[sys.argv.index("--email") + 1]
    config = os.path.join(folder, ".claude.json") if folder else os.path.join(os.environ["HOME"], ".claude.json")
    data = json.load(open(config)) if os.path.exists(config) else {}
    data["oauthAccount"] = {"emailAddress": email, "accountUuid": "acct-" + email}
    json.dump(data, open(config, "w"))
    service = "Claude Code-credentials"
    if folder:
        service += "-" + hashlib.sha256(folder.encode()).hexdigest()[:8]
    db = os.environ["FAKE_KEYCHAIN"]
    items = json.load(open(db)) if os.path.exists(db) else {}
    items[service] = json.dumps({"claudeAiOauth": {"accountUuid": "acct-" + email, "accessToken": "secret"}})
    json.dump(items, open(db, "w"))
if sys.argv[1:3] in (["mcp", "add"], ["mcp", "remove"]):
    # As Claude Code keeps user-scope servers: in the folder's .claude.json.
    config = os.path.join(folder, ".claude.json") if folder else os.path.join(os.environ["HOME"], ".claude.json")
    data = json.load(open(config)) if os.path.exists(config) else {}
    servers = data.setdefault("mcpServers", {})
    rest = [a for a in sys.argv[3:] if a not in ("--scope", "user")]
    if sys.argv[2] == "add":
        name, command = rest[0], rest[rest.index("--") + 1:]
        servers[name] = {"type": "stdio", "command": command[0], "args": command[1:]}
    else:
        servers.pop(rest[0], None)
    json.dump(data, open(config, "w"))
"""


def service(folder):
    return "Claude Code-credentials-" + hashlib.sha256(str(folder).encode()).hexdigest()[:8]


class ClaudeAsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(os.path.realpath(self.tmp.name))
        self.home = root / "home"
        self.claude = self.home / ".claude"
        bin_dir = root / "bin"
        bin_dir.mkdir()
        for name, text in (("security", FAKE_SECURITY), ("claude", FAKE_CLAUDE)):
            (bin_dir / name).write_text(text)
            (bin_dir / name).chmod(0o755)
        self.keychain = root / "keychain.json"
        self.log = root / "claude.log"
        self.env = {"HOME": str(self.home), "PATH": f"{bin_dir}:/usr/bin:/bin", "USER": "me",
                    "FAKE_KEYCHAIN": str(self.keychain), "FAKE_CLAUDE_LOG": str(self.log)}

        # ~/.claude labelled as one account, its saved sign-in another's: the
        # state a /login inside the folder leaves behind.
        for folder in ("hooks", "plugins", "skills/tidy", "skills/notes", "skills/synced/org_acct", "skills/.trash",
                       "projects/-code-app", "file-history", "paste-cache", "session-env"):
            (self.claude / folder).mkdir(parents=True)
        (self.claude / "history.jsonl").write_text("")
        (self.claude / "settings.json").write_text(json.dumps({"theme": "light", "model": "opus"}))
        (self.claude / "CLAUDE.md").write_text("# shared\n")
        self.write_json(self.home / ".claude.json", {
            "theme": "light", "editorMode": "vim", "hasCompletedOnboarding": True, "numStartups": 40,
            "oauthAccount": {"emailAddress": "me@personal.example", "accountUuid": "acct-me@personal.example"},
            "projects": {"/code/app": {"hasTrustDialogAccepted": True, "allowedTools": ["Bash(make)"],
                                       "lastCost": 3.5, "lastSessionId": "x"},
                         "/code/scratch": {"lastCost": 1}},
        })
        self.set_keychain({"Claude Code-credentials": {"accountUuid": "acct-other"}})

    def tearDown(self):
        self.tmp.cleanup()

    def write_json(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def set_keychain(self, items):
        self.write_json(self.keychain, {k: json.dumps({"claudeAiOauth": v}) for k, v in items.items()})

    def add_folder(self, name, email, signed_in=True):
        folder = self.home / f".claude-{name}"
        self.write_json(folder / ".claude.json", {"oauthAccount": {"emailAddress": email, "accountUuid": "acct-" + email}})
        if signed_in:
            items = json.loads(self.keychain.read_text())
            items[service(folder)] = json.dumps({"claudeAiOauth": {"accountUuid": "acct-" + email}})
            self.keychain.write_text(json.dumps(items))
        return folder

    def run_tool(self, *args, **env):
        return subprocess.run([sys.executable, str(SCRIPT), *args], env={**self.env, **env},
                              capture_output=True, text=True)

    def calls(self, mcp=False):
        """claude's runs; those that register the agent-browser MCP server only when asked."""
        if not self.log.exists():
            return []
        runs = [json.loads(line) for line in self.log.read_text().splitlines()]
        return [run for run in runs if (run["argv"][:1] == ["mcp"]) == mcp]

    def test_keychain_item_names_match_claude_code(self):
        # Observed on a real Mac: this folder's sign-in is in ...-c0983131.
        self.assertEqual(MODULE.slot(Path("/Users/ali/.claude-alpha")), "Claude Code-credentials-c0983131")
        self.assertEqual(MODULE.slot(MODULE.DEFAULT), "Claude Code-credentials")

    def test_add_creates_a_linked_folder_and_signs_it_in(self):
        result = self.run_tool("add", "work", "me@work.example")
        self.assertEqual(result.returncode, 0, result.stderr)
        folder = self.home / ".claude-work"
        self.assertEqual(oct(folder.stat().st_mode & 0o777), "0o700")
        for item in ("settings.json", "CLAUDE.md", "hooks", "plugins", "projects", "history.jsonl",
                     "file-history", "paste-cache", "session-env"):
            self.assertEqual(os.readlink(folder / item), str(self.claude / item))
        self.assertEqual(sorted(p.name for p in (folder / "skills").iterdir()), ["notes", "tidy"])
        self.assertEqual(os.readlink(folder / "skills" / "tidy"), str(self.claude / "skills" / "tidy"))
        config = json.loads((folder / ".claude.json").read_text())
        self.assertEqual(config["theme"], "light")
        self.assertEqual(config["editorMode"], "vim")
        self.assertNotIn("numStartups", config)
        self.assertEqual(config["projects"], {"/code/app": {"hasTrustDialogAccepted": True, "allowedTools": ["Bash(make)"]}})
        self.assertEqual(config["oauthAccount"]["emailAddress"], "me@work.example")
        self.assertEqual(self.calls(), [{"argv": ["auth", "login", "--email", "me@work.example"],
                                         "dir": str(folder), "child": False}])
        self.assertIn("work: me@work.example, signed in", result.stdout)

    def test_add_reuses_a_folder_already_signed_in_as_that_email(self):
        folder = self.add_folder("project", "me@company.example")
        result = self.run_tool("add", "company", "me@company.example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(self.home / ".claude-company"), str(folder))
        self.assertEqual(self.calls(), [])  # no browser
        self.assertIn("signed in", result.stdout)

    def test_add_signs_in_where_the_saved_sign_in_is_another_account(self):
        result = self.run_tool("add", "personal", "me@personal.example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(self.home / ".claude-personal"), str(self.claude))
        # Plain claude's folder: CLAUDE_CONFIG_DIR must be unset, not ~/.claude,
        # or Claude Code would use a different keychain item.
        self.assertEqual(self.calls()[0]["dir"], None)
        listing = self.run_tool().stdout
        self.assertRegex(listing, r"\* personal\s+me@personal\.example\s+~/\.claude \(default\)\s+signed in")

    def test_add_fails_loudly_when_the_browser_approves_another_account(self):
        result = self.run_tool("add", "work", "me@work.example", FAKE_LOGIN_AS="someone@else.example")
        self.assertEqual(result.returncode, 1)
        self.assertIn("signed in as someone@else.example, not me@work.example", result.stderr)

    def test_add_refuses_a_name_taken_by_another_account(self):
        self.add_folder("work", "me@work.example")
        result = self.run_tool("add", "work", "me@other.example")
        self.assertEqual(result.returncode, 2)
        self.assertIn("work is me@work.example", result.stderr)
        for bad in ("add", "Work", "-x"):
            self.assertEqual(self.run_tool("add", bad, "me@x.example").returncode, 2)

    def test_list_groups_names_and_shows_each_sign_in(self):
        folder = self.add_folder("project", "me@company.example")
        (self.home / ".claude-company").symlink_to(folder)
        self.add_folder("spare", "me@spare.example", signed_in=False)
        lines = self.run_tool(CLAUDE_CONFIG_DIR=str(folder)).stdout.splitlines()
        self.assertRegex(lines[0], r"^  -\s+me@personal\.example\s+~/\.claude \(default\)\s+saved sign-in is another account$")
        self.assertRegex(lines[1], r"^\* company, project\s+me@company\.example\s+~/\.claude-project\s+signed in$")
        self.assertRegex(lines[2], r"^  spare\s+me@spare\.example\s+~/\.claude-spare\s+not signed in$")
        self.assertIn("to fix: name it: claude-as add NAME me@personal.example", lines)
        self.assertIn("to fix: claude-as login spare", lines)
        self.assertIn("plain claude everywhere: ~/.claude  (claude-as use NAME)", lines)

    def test_env_and_run_pick_the_folder(self):
        folder = self.add_folder("work", "me@work.example")
        (self.home / ".claude-personal").symlink_to(self.claude)
        self.assertEqual(self.run_tool("env", "personal").stdout,
                         "export CLAUDE_AS=personal\nunset CLAUDE_CONFIG_DIR\n")
        self.assertEqual(self.run_tool("env", "work").stdout,
                         f"export CLAUDE_AS=work\nexport CLAUDE_CONFIG_DIR={folder}\n")
        result = self.run_tool("work", "--resume", "-p", "hi", CLAUDE_CODE_SESSION_ID="parent")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[-1], {"argv": ["--resume", "-p", "hi"], "dir": str(folder), "child": False})
        self.run_tool("personal", CLAUDE_CONFIG_DIR=str(folder))
        self.assertEqual(self.calls()[-1]["dir"], None)
        missing = self.run_tool("nobody")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("no account called nobody (have: personal, work)", missing.stderr)

    def test_sync_takes_back_a_replaced_settings_file_and_follows_skills(self):
        self.run_tool("add", "work", "me@work.example")
        folder = self.home / ".claude-work"
        # Claude Code saved settings by rename: the link is now a file.
        (folder / "settings.json").unlink()
        (folder / "settings.json").write_text(json.dumps({"theme": "dark", "effort": "high"}))
        (self.claude / "skills" / "new").mkdir()
        (self.claude / "skills" / "notes").rmdir()
        result = self.run_tool("sync")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(folder / "settings.json"), str(self.claude / "settings.json"))
        merged = json.loads((self.claude / "settings.json").read_text())
        self.assertEqual(merged, {"theme": "dark", "model": "opus", "effort": "high"})
        kept = list(folder.glob("settings.json.claude-as-*"))
        self.assertEqual(len(kept), 1)
        self.assertEqual(json.loads(kept[0].read_text()), {"theme": "dark", "effort": "high"})
        self.assertEqual(sorted(p.name for p in (folder / "skills").iterdir()), ["new", "tidy"])
        self.assertEqual(self.run_tool("sync").stdout, "")  # nothing left to do

    def test_sync_keeps_a_differing_folder_aside(self):
        folder = self.add_folder("work", "me@work.example")
        (folder / "hooks").mkdir()
        (folder / "hooks" / "own.sh").write_text("echo own\n")
        (folder / "CLAUDE.md").write_text("# shared\n")
        output = self.run_tool("sync").stdout
        self.assertEqual(os.readlink(folder / "hooks"), str(self.claude / "hooks"))
        self.assertEqual([p.name for p in folder.glob("hooks.claude-as-*/*")], ["own.sh"])
        self.assertIn("a copy of ~/.claude/CLAUDE.md", output)
        self.assertEqual(list(folder.glob("CLAUDE.md.claude-as-*")), [])

    def test_use_sets_the_account_plain_claude_uses_everywhere(self):
        folder = self.add_folder("work", "me@work.example")
        (self.home / ".claude-personal").symlink_to(self.claude)
        state = self.home / ".config" / "claude-as" / "current"
        result = self.run_tool("use", "work")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state.read_text(), f"{folder}\n")
        self.assertIn("plain claude is now work (me@work.example) everywhere", result.stdout)
        self.assertEqual(self.run_tool("use").stdout, "plain claude everywhere: work (me@work.example)\n")
        self.assertIn("plain claude everywhere: work  (claude-as use NAME)", self.run_tool().stdout)
        # Unpinning a shell follows the global account again.
        self.assertEqual(self.run_tool("env").stdout, f"unset CLAUDE_AS\nexport CLAUDE_CONFIG_DIR={folder}\n")
        pinned = self.run_tool(CLAUDE_AS="personal").stdout
        self.assertIn("this shell is pinned to personal", pinned)
        self.run_tool("use", "personal")
        self.assertEqual(state.read_text(), "")  # the default: CLAUDE_CONFIG_DIR unset
        self.assertEqual(self.run_tool("env").stdout, "unset CLAUDE_AS\nunset CLAUDE_CONFIG_DIR\n")

    def test_a_sign_in_gives_every_account_the_agent_browser_server_once(self):
        result = self.run_tool("add", "work", "me@work.example")
        self.assertEqual(result.returncode, 0, result.stderr)
        command = {"type": "stdio", "command": str(self.home / "bin" / "agent-browser"), "args": ["mcp"]}
        for config in (self.home / ".claude.json", self.home / ".claude-work" / ".claude.json"):
            self.assertEqual(json.loads(config.read_text())["mcpServers"], {"agent-browser": command}, config)
        added = [run for run in self.calls(mcp=True) if run["argv"][1] == "add"]
        self.assertEqual(sorted(run["dir"] or "" for run in added), ["", str(self.home / ".claude-work")])
        self.assertFalse(any(run["child"] for run in added))
        self.run_tool("login", "work")
        self.assertEqual(len([run for run in self.calls(mcp=True) if run["argv"][1] == "add"]), 2, "not again")

    def test_use_says_what_chrome_does_once_its_extension_is_loaded(self):
        folder = self.add_folder("work", "me@work.example")
        data = json.loads((folder / ".claude.json").read_text())
        data["oauthAccount"]["organizationUuid"] = "org-work"
        self.write_json(folder / ".claude.json", data)
        self.assertNotIn("Chrome", self.run_tool("use", "work").stdout)  # not set up: says nothing
        hosts = self.home / "Library" / "Application Support" / "Google" / "Chrome" / "NativeMessagingHosts"
        self.write_json(hosts / "com.dotfiles.claude_as.json", {})
        self.write_json(self.home / ".cache" / "claude-as" / "chrome.json", {"extension": "1.0", "pid": None})
        result = self.run_tool("use", "work")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Chrome: switches to work when it next opens", result.stdout)

    def test_use_warns_about_an_account_that_is_not_signed_in(self):
        self.add_folder("spare", "me@spare.example", signed_in=False)
        result = self.run_tool("use", "spare")
        self.assertEqual(result.returncode, 1)
        self.assertIn("spare: not signed in. Fix: claude-as login spare", result.stderr)
        self.assertEqual(self.run_tool("use", "nobody").returncode, 2)

    def test_shell_hook_follows_use_unless_pinned(self):
        folder = self.add_folder("work", "me@work.example")
        state = self.home / ".config" / "claude-as" / "current"
        state.parent.mkdir(parents=True)

        def hook(contents, **env):
            if contents is None:
                state.unlink(missing_ok=True)
            else:
                state.write_text(contents)
            script = (f"source {ROOT / 'shell' / 'functions'}; _claude_as_follow; "
                      "print -r -- ${CLAUDE_CONFIG_DIR-unset}")
            done = subprocess.run(["zsh", "-f", "-c", script], capture_output=True, text=True,
                                  env={"HOME": str(self.home), "PATH": "/usr/bin:/bin", "DOTFILES": str(ROOT), **env})
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout.strip()

        self.assertEqual(hook(f"{folder}\n"), str(folder))
        self.assertEqual(hook(f"{folder}\n", CLAUDE_CONFIG_DIR="/old"), str(folder))
        self.assertEqual(hook("", CLAUDE_CONFIG_DIR="/old"), "unset")
        self.assertEqual(hook(None, CLAUDE_CONFIG_DIR="/old"), "unset")
        self.assertEqual(hook(f"{folder}\n", CLAUDE_AS="personal", CLAUDE_CONFIG_DIR="/pinned"), "/pinned")
        self.assertEqual(hook(f"{folder}\n", CLAUDECODE="1"), "unset")

    def test_sync_merges_session_history_an_account_kept_on_its_own(self):
        folder = self.add_folder("work", "me@work.example")
        own, shared = folder / "projects" / "-code-app", self.claude / "projects" / "-code-app"
        own.mkdir(parents=True)
        (own / "new-session.jsonl").write_text("new\n")
        (own / "same.jsonl").write_text("same\n")
        (own / "clash.jsonl").write_text("mine\n")
        (own / "memory").mkdir()
        (own / "memory" / "fact.md").write_text("fact\n")
        # A link Claude Code made to reach a session in ~/.claude.
        (folder / "projects" / "-code-app.4b8f").symlink_to(shared)
        (shared / "same.jsonl").write_text("same\n")
        (shared / "clash.jsonl").write_text("theirs\n")
        line = lambda text, at: json.dumps({"display": text, "timestamp": at})
        (folder / "history.jsonl").write_text(line("b", 2) + "\n" + line("a", 1) + "\n")
        (self.claude / "history.jsonl").write_text(line("a", 1) + "\n" + line("c", 3) + "\n")

        result = self.run_tool("sync")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(folder / "projects"), str(self.claude / "projects"))
        self.assertEqual(os.readlink(folder / "history.jsonl"), str(self.claude / "history.jsonl"))
        self.assertEqual((shared / "new-session.jsonl").read_text(), "new\n")
        self.assertEqual((shared / "memory" / "fact.md").read_text(), "fact\n")
        self.assertEqual((shared / "clash.jsonl").read_text(), "theirs\n")
        kept = list(folder.glob("projects.claude-as-*"))
        self.assertEqual(len(kept), 1)
        self.assertEqual(sorted(p.name for p in kept[0].rglob("*") if p.is_file()), ["clash.jsonl"])
        self.assertFalse(os.path.lexists(self.claude / "projects" / "-code-app.4b8f"))
        history = [json.loads(l)["display"] for l in (self.claude / "history.jsonl").read_text().splitlines()]
        self.assertEqual(history, ["a", "b", "c"])
        self.assertIn("merged 1 lines of ~/.claude-work/history.jsonl", result.stdout)

    def test_add_with_no_arguments_sets_up_every_listed_account(self):
        accounts = self.home / ".config" / "claude-as" / "accounts"
        accounts.parent.mkdir(parents=True)
        accounts.write_text("# name  email  [default]\n"
                            "main  me@main.example  default\n"
                            "work  me@work.example\n")
        result = self.run_tool("add")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(self.home / ".claude-main"), str(self.claude))
        self.assertTrue((self.home / ".claude-work").is_dir())
        self.assertEqual([(c["argv"][-1], c["dir"]) for c in self.calls()],
                         [("me@main.example", None), ("me@work.example", str(self.home / ".claude-work"))])
        # Run again: everything is signed in, so no browser.
        again = self.run_tool("add")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(len(self.calls()), 2)
        accounts.write_text(accounts.read_text() + "spare  me@spare.example\n")
        self.assertIn("to fix: set up spare: claude-as add", self.run_tool().stdout)
        accounts.write_text("main\n")
        self.assertEqual(self.run_tool("add").returncode, 2)


if __name__ == "__main__":
    unittest.main()
