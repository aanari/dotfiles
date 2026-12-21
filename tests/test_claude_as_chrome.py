import base64
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import shlex
import tempfile
import threading
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "claude-as-chrome"


def load(home):
    """The script as a module, with HOME pointing at a test folder."""
    os.environ["HOME"] = str(home)
    loader = importlib.machinery.SourceFileLoader("claude_as_chrome", str(SCRIPT))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class FakeKeychain:
    """`security` as the script calls it, kept in a dict of service -> secret."""

    def __init__(self):
        self.items = {}
        self.argv_secrets = 0

    def __call__(self, args, stdin=None):
        limit = None
        if args == ["-i"]:
            args = shlex.split(stdin)
            limit = 4030  # what security -i keeps of a longer line
        elif args[0] == "add-generic-password":
            self.argv_secrets += 1
        service = args[args.index("-s") + 1]
        code, out = 0, ""
        if args[0] == "add-generic-password":
            value = args[args.index("-w") + 1]
            self.items[service] = value[:limit]
        elif args[0] == "find-generic-password":
            if service not in self.items:
                code = 44
            elif "-w" in args:
                out = self.items[service] + "\n"
        elif args[0] == "delete-generic-password":
            code = 0 if self.items.pop(service, None) is not None else 44
        return type("Done", (), {"returncode": code, "stdout": out, "stderr": ""})()


class Pipe:
    """One direction of the native messaging connection."""

    def __init__(self):
        read, write = os.pipe()
        self.reader = os.fdopen(read, "rb", buffering=0)
        self.writer = os.fdopen(write, "wb", buffering=0)


class ClaudeAsChromeTest(unittest.TestCase):
    def setUp(self):
        self.saved_home = os.environ.get("HOME")
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(os.path.realpath(self.tmp.name))
        (self.home / ".claude").mkdir()
        (self.home / ".claude.json").write_text(json.dumps(
            {"oauthAccount": {"emailAddress": "me@example.com", "organizationUuid": "ORG-ME"}}))
        (self.home / ".claude-me").symlink_to(self.home / ".claude")
        self.work = self.home / ".claude-work"
        self.work.mkdir()
        (self.work / ".claude.json").write_text(json.dumps(
            {"oauthAccount": {"emailAddress": "work@example.com", "organizationUuid": "ORG-WORK"}}))
        self.chrome = load(self.home)
        self.keychain = FakeKeychain()
        self.chrome.security = self.keychain
        self.expires = time.time() + 86400

    def tearDown(self):
        if self.saved_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = self.saved_home
        self.tmp.cleanup()

    def use(self, folder):
        """What `claude-as use` writes."""
        current = self.chrome.accounts_tool.GLOBAL
        current.parent.mkdir(parents=True, exist_ok=True)
        current.write_text("" if folder == self.home / ".claude" else f"{folder}\n")

    def cookies(self, org, extra=0):
        return [{"name": "sessionKey", "value": "sk-" + org + "x" * extra, "domain": ".claude.ai",
                 "hostOnly": False, "path": "/", "secure": True, "httpOnly": True,
                 "sameSite": "lax", "session": False, "expirationDate": self.expires},
                {"name": "lastActiveOrg", "value": org, "domain": ".claude.ai", "hostOnly": False,
                 "path": "/", "secure": True, "httpOnly": False, "sameSite": "lax", "session": True}]

    def test_the_extension_id_is_the_one_its_manifest_key_gives(self):
        manifest = json.loads((ROOT / "config" / "chrome" / "claude-as" / "manifest.json").read_text())
        digest = hashlib.sha256(base64.b64decode(manifest["key"])).hexdigest()[:32]
        self.assertEqual("".join(chr(ord("a") + int(c, 16)) for c in digest), self.chrome.EXTENSION_ID)

    def test_install_registers_the_host_once(self):
        self.assertEqual(self.chrome.cmd_install(quiet=True), 0)
        manifest = json.loads(self.chrome.manifest_path().read_text())
        self.assertEqual(manifest["name"], "com.dotfiles.claude_as")
        self.assertEqual(manifest["path"], str(SCRIPT.resolve()))
        self.assertEqual(manifest["allowed_origins"], [f"chrome-extension://{self.chrome.EXTENSION_ID}/"])
        before = self.chrome.manifest_path().stat().st_mtime_ns
        self.chrome.cmd_install(quiet=True)
        self.assertEqual(self.chrome.manifest_path().stat().st_mtime_ns, before)

    def test_cookies_go_through_the_keychain_compressed_and_come_back(self):
        cookies = self.cookies("org-me")
        self.assertTrue(self.chrome.keep_cookies("org-me", cookies))
        self.assertEqual(self.chrome.kept_cookies("org-me"), cookies)
        self.assertEqual(self.keychain.argv_secrets, 0)
        self.assertNotIn("sk-org-me", self.keychain.items["claude-as chrome org-me"])
        self.assertTrue(self.chrome.forget_cookies("org-me"))
        self.assertIsNone(self.chrome.kept_cookies("org-me"))

    def test_cookies_too_long_for_security_i_go_on_the_command_line(self):
        cookies = self.cookies("org-me")
        cookies[0]["value"] = base64.b64encode(os.urandom(4000)).decode()  # does not compress
        self.assertTrue(self.chrome.keep_cookies("org-me", cookies))
        self.assertEqual(self.keychain.argv_secrets, 1)

    def test_the_host_wants_the_chosen_account_and_keeps_the_one_it_leaves(self):
        self.use(self.work)
        to_host, from_host = Pipe(), Pipe()
        done = threading.Thread(target=self.chrome.host, args=(to_host.reader, from_host.writer, 0.05))
        done.start()
        try:
            self.chrome.write_message(to_host.writer, {"type": "hello", "version": "1.0"})
            want = self.chrome.read_message(from_host.reader)
            self.assertEqual((want["type"], want["org"], want["name"]), ("want", "org-work", "work"))
            self.assertEqual(want["cookies"], [])

            # Before switching away, the extension hands over what it leaves.
            self.chrome.write_message(to_host.writer, {"type": "save", "org": "org-me",
                                                        "cookies": self.cookies("org-me")})
            self.chrome.write_message(to_host.writer, {"type": "result", "state": "sign_in", "org": "org-work"})
            time.sleep(0.2)
            self.assertEqual(self.chrome.kept_cookies("org-me"), self.cookies("org-me"))
            self.assertIsNone(self.chrome.read_state()["chrome_org"])

            # claude-as use me: the host notices and sends me's kept cookies.
            time.sleep(0.05)
            self.use(self.home / ".claude")
            want = self.chrome.read_message(from_host.reader)
            self.assertEqual((want["org"], want["name"], want["email"]), ("org-me", "me", "me@example.com"))
            self.assertEqual(want["cookies"][0]["value"], "sk-org-me")
            self.chrome.write_message(to_host.writer, {"type": "result", "state": "switched", "org": "org-me"})
            time.sleep(0.2)
            state = self.chrome.read_state()
            self.assertEqual(state["chrome_org"], "org-me")
            self.assertEqual(state["result"]["state"], "switched")
            self.assertEqual(state["pid"], os.getpid())
        finally:
            to_host.writer.close()
            done.join(5)
        self.assertFalse(done.is_alive())
        self.assertIsNone(self.chrome.read_state()["pid"])

    def test_follow_says_nothing_until_chrome_is_set_up(self):
        self.assertIsNone(self.chrome.follow(self.work, wait=0.1))
        self.chrome.cmd_install(quiet=True)
        self.assertIn("load the extension", self.chrome.follow(self.work, wait=0.1))
        self.chrome.write_state(extension="1.0", pid=None)
        self.assertEqual(self.chrome.follow(self.work, wait=0.1), "Chrome: switches to work when it next opens")

    def test_follow_waits_for_the_switch(self):
        self.chrome.cmd_install(quiet=True)
        self.chrome.write_state(extension="1.0", pid=os.getpid())

        def extension_answers():
            time.sleep(0.3)
            self.chrome.write_state(result={"state": "switched", "org": "org-work", "at": time.time()})

        threading.Thread(target=extension_answers).start()
        self.assertEqual(self.chrome.follow(self.work, wait=5),
                         "Chrome: claude.ai and Claude in Chrome switched to work")

    def test_follow_passes_on_a_first_sign_in(self):
        self.chrome.cmd_install(quiet=True)
        self.chrome.write_state(extension="1.0", pid=os.getpid(),
                                result={"state": "sign_in", "org": "org-work", "at": time.time() + 1})
        line = self.chrome.follow(self.work, wait=1)
        self.assertIn("sign in to claude.ai as work@example.com", line)

    def test_status_names_accounts_and_what_switching_needs(self):
        self.chrome.cmd_install(quiet=True)
        self.chrome.write_state(extension="1.0", pid=None, chrome_org="org-me")
        self.chrome.keep_cookies("org-work", self.cookies("org-work"))
        out = io.StringIO()
        from contextlib import redirect_stdout
        with redirect_stdout(out):
            self.assertEqual(self.chrome.cmd_status(), 0)
        text = out.getvalue()
        self.assertIn("Chrome: claude.ai is me (when last open)", text)
        self.assertIn("switches straight to: me, work", text)


if __name__ == "__main__":
    unittest.main()
