import importlib.machinery
import importlib.util
import io
import json
import math
import os
import tempfile
import time
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "claude-top"
NOW = time.time()


def load(home):
    """The script as a module, with HOME pointing at a test folder."""
    os.environ["HOME"] = str(home)
    loader = importlib.machinery.SourceFileLoader("claude_top", str(SCRIPT))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


def iso(stamp):
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(stamp))


def answer(five=4.8, week=79.4, fable=100.0):
    """The usage endpoint's answer, cut down to what claude-top reads. Its rounded
    figures are rounded up, as the real one's are (79.4 precise, 80 shown)."""
    round = math.ceil
    return {
        "five_hour": {"utilization": round(five), "utilization_precise": five, "resets_at": iso(NOW + 3600)},
        "seven_day": {"utilization": round(week), "utilization_precise": week, "resets_at": iso(NOW + 2 * 86400)},
        "seven_day_opus": None,
        "extra_usage": {"is_enabled": False},
        "limits": [
            {"kind": "session", "percent": round(five), "percent_precise": five, "resets_at": iso(NOW + 3600)},
            {"kind": "weekly_all", "percent": round(week), "percent_precise": week,
             "resets_at": iso(NOW + 2 * 86400)},
            {"kind": "weekly_scoped", "percent": round(fable), "percent_precise": fable,
             "resets_at": iso(NOW + 2 * 86400), "is_active": fable >= 100,
             "scope": {"model": {"id": None, "display_name": "Fable"}, "surface": None}, "scope_key": "fable"},
        ],
    }


class ClaudeTopTest(unittest.TestCase):
    def setUp(self):
        self.saved_home = os.environ.get("HOME")
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / ".claude").mkdir()
        (self.home / ".claude.json").write_text(json.dumps({"oauthAccount": {"emailAddress": "me@example.com"}}))
        (self.home / ".claude-me").symlink_to(self.home / ".claude")
        work = self.home / ".claude-work"
        work.mkdir()
        (work / ".claude.json").write_text(json.dumps({"oauthAccount": {"emailAddress": "work@example.com"}}))
        self.top = load(self.home)
        self.work = work
        self.creds = {}
        self.renewed = []
        self.asked = []
        self.answers = {}
        self.top.read_credentials = lambda folder: self.creds.get(folder)
        self.top.renew = self.renew
        self.top.fetch_usage = self.fetch

    def tearDown(self):
        if self.saved_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = self.saved_home
        self.tmp.cleanup()

    def renew(self, folder):
        self.renewed.append(folder)
        self.creds[folder] = self.token("fresh")

    def fetch(self, token):
        self.asked.append(token)
        result = self.answers.get(token, answer())
        if isinstance(result, Exception):
            raise result
        return result

    def token(self, name, hours=6):
        return {"accessToken": name, "expiresAt": (time.time() + hours * 3600) * 1000,
                "subscriptionType": "max", "rateLimitTier": "default_claude_max_20x"}

    def test_reads_the_windows_and_per_model_limits(self):
        usage = self.top.windows(answer())
        self.assertEqual(usage["five_hour"]["percent"], 5)
        self.assertEqual(usage["seven_day"]["percent"], 80)
        self.assertAlmostEqual(usage["seven_day"]["resets_at"], NOW + 2 * 86400, delta=1)
        self.assertEqual([(m["name"], m["percent"], m["active"]) for m in usage["models"]], [("Fable", 100.0, True)])

    def test_reads_the_older_shape_without_a_limits_list(self):
        body = answer()
        del body["limits"]
        body["seven_day_opus"] = {"utilization": 12, "resets_at": iso(NOW + 86400)}
        usage = self.top.windows(body)
        self.assertEqual(usage["seven_day"]["percent"], 80)
        self.assertEqual(usage["models"][0]["name"], "Opus")

    def test_plan_names(self):
        self.assertEqual(self.top.plan_of({"rateLimitTier": "default_claude_max_20x"}), "Max 20x")
        self.assertEqual(self.top.plan_of({"rateLimitTier": "default_claude_max_5x"}), "Max 5x")
        self.assertEqual(self.top.plan_of({"subscriptionType": "pro"}), "Pro")

    def test_a_good_sign_in_is_used_as_it_is(self):
        self.creds[self.work] = self.token("work")
        result = self.top.check(self.work)
        self.assertEqual(self.asked, ["work"])
        self.assertEqual(self.renewed, [])
        self.assertEqual(result["plan"], "Max 20x")
        self.assertEqual(result["usage"]["seven_day"]["percent"], 80)

    def test_an_expired_sign_in_is_renewed_by_claude_code_first(self):
        self.creds[self.work] = self.token("old", hours=-5)
        result = self.top.check(self.work)
        self.assertEqual(self.renewed, [self.work])
        self.assertEqual(self.asked, ["fresh"])
        self.assertIn("usage", result)

    def test_a_sign_in_that_will_not_renew_says_so(self):
        self.creds[self.work] = self.token("old", hours=-5)
        self.top.renew = lambda folder: self.renewed.append(folder)
        result = self.top.check(self.work)
        self.assertEqual(result["problem"], "sign-in expired")
        self.assertEqual(self.asked, [])

    def test_a_refused_token_is_renewed_once_and_asked_again(self):
        self.creds[self.work] = self.token("revoked")
        self.answers["revoked"] = urllib.error.HTTPError("u", 401, "no", {}, None)
        result = self.top.check(self.work)
        self.assertEqual(self.renewed, [self.work])
        self.assertEqual(self.asked, ["revoked", "fresh"])
        self.assertIn("usage", result)

    def test_no_sign_in_and_too_many_requests(self):
        self.assertEqual(self.top.check(self.work), {"problem": "not signed in"})
        self.creds[self.work] = self.token("busy")
        self.answers["busy"] = urllib.error.HTTPError("u", 429, "slow down", {}, None)
        self.assertTrue(self.top.check(self.work)["problem"].startswith("asked too often; next try "))

    def test_the_board_keeps_last_answers_without_sign_ins(self):
        self.creds[self.home / ".claude"] = self.token("me")
        self.creds[self.work] = self.token("work")
        board = self.top.Board()
        board.refresh()
        saved = json.loads(self.top.CACHE.read_text())
        self.assertEqual(set(saved), {str(self.home / ".claude"), str(self.work)})
        self.assertNotIn("accessToken", self.top.CACHE.read_text())
        self.assertEqual(self.top.Board().rows[str(self.work)]["plan"], "Max 20x")

    def test_each_account_is_asked_about_once_per_interval_even_across_runs(self):
        self.creds[self.home / ".claude"] = self.token("me")
        self.creds[self.work] = self.token("work")
        board = self.top.Board()
        self.assertEqual(board.refresh(min_age=self.top.EVERY), 2)
        self.assertEqual(board.refresh(min_age=self.top.EVERY), 0)
        self.assertEqual(self.top.Board().refresh(min_age=self.top.EVERY), 0)  # opened again
        self.assertEqual(self.top.Board().refresh(min_age=self.top.PRINT_GAP), 0)  # --print soon after
        self.assertEqual(len(self.asked), 2)
        upcoming = board.next_check(self.top.EVERY)
        self.assertAlmostEqual(upcoming, time.time() + self.top.EVERY, delta=5)

    def test_too_many_requests_leaves_the_account_alone_for_a_while(self):
        self.creds[self.work] = self.token("busy")
        self.answers["busy"] = urllib.error.HTTPError("u", 429, "slow down", {"Retry-After": "7200"}, None)
        board = self.top.Board()
        board.refresh()
        row = board.rows[str(self.work)]
        self.assertAlmostEqual(row["retry_at"], time.time() + 7200, delta=5)
        self.assertEqual(board.refresh(min_age=0), 1, "only ~/.claude, which has no sign-in")
        self.assertEqual(self.asked, ["busy"])
        self.assertIn("retry_at", self.top.Board().rows[str(self.work)], "kept across runs")
        self.answers["short"] = urllib.error.HTTPError("u", 429, "slow down", {}, None)
        self.creds[self.work] = self.token("short")
        board.rows[str(self.work)]["retry_at"] = 0
        board.refresh(min_age=0)
        self.assertAlmostEqual(board.rows[str(self.work)]["retry_at"], time.time() + self.top.BACKOFF, delta=5)

    def test_a_problem_keeps_the_last_numbers(self):
        board = self.top.Board()
        board.take(self.work, {"plan": "Max 20x", "usage": self.top.windows(answer()), "fetched": NOW})
        board.take(self.work, {"plan": "Max 20x", "problem": "offline (no route)"})
        row = board.rows[str(self.work)]
        self.assertIn("usage", row)
        self.assertEqual(row["problem"], "offline (no route)")
        board.take(self.work, {"plan": "Max 20x", "usage": self.top.windows(answer()), "fetched": NOW})
        self.assertNotIn("problem", board.rows[str(self.work)])

    def test_a_window_that_reset_since_the_last_answer_shows_nothing_used(self):
        old = {"percent": 80.0, "resets_at": NOW - 60}
        cell = self.top.look.ANSI.sub("", self.top.limit_cell(old, self.top.WINDOWS["seven_day"], 8, NOW, False))
        self.assertIn("0%", cell)
        self.assertNotIn("80%", cell)

    def test_print_lists_every_account_with_its_week(self):
        self.creds[self.home / ".claude"] = self.token("me")
        self.creds[self.work] = self.token("work")
        self.answers["me"] = answer(week=12.0, fable=0.0)
        out = io.StringIO()
        with redirect_stdout(out):
            self.top.print_once(width=200)
        text = out.getvalue()
        self.assertNotIn("\033[", text)
        # The first column marks the account plain claude uses (here ~/.claude).
        lines = {line.replace("●", "").split()[0]: line for line in text.splitlines()[1:] if line.strip()}
        self.assertTrue(text.splitlines()[1].startswith("●"))
        self.assertIn("12%", lines["me"])
        self.assertIn("80%", lines["work"])
        self.assertIn("Fable 100%", lines["work"])
        self.assertIn("work@example.com", lines["work"])

    def table(self, width):
        board = self.top.Board()
        board.take(self.work, {"plan": "Max 20x", "usage": self.top.windows(answer()), "fetched": NOW})
        _, rows_for = self.top.account_rows(board, NOW, "as listed", 600)
        return [self.top.look.ANSI.sub("", line) for line in self.top.table(rows_for, width)]

    def test_the_week_comes_first_and_stays_however_narrow(self):
        wide = self.table(300)
        header = wide[0]
        self.assertLess(header.index("THIS WEEK"), header.index("WEEK RESETS"))
        self.assertLess(header.index("WEEK RESETS"), header.index("5 HOURS"))
        self.assertIn("EMAIL", header)
        work = next(line for line in wide if "work" in line)
        self.assertRegex(work, r"in (1d23h|2d0h)")  # the week resets in two days
        self.assertIn("in 59m", work)     # and the 5-hour window in an hour
        narrow = self.table(60)
        self.assertNotIn("EMAIL", narrow[0])
        self.assertNotIn("5 HOURS", narrow[0])
        self.assertIn("THIS WEEK", narrow[0])
        self.assertIn("WEEK RESETS", narrow[0])
        self.assertTrue(all(len(line) <= 60 for line in narrow if "not signed in" not in line))

    def test_a_note_runs_across_instead_of_widening_a_column(self):
        # ~/.claude has no sign-in: its note must not push the table narrower.
        board = self.top.Board()
        board.take(self.home / ".claude", {"problem": "not signed in"})
        board.take(self.work, {"plan": "Max 20x", "usage": self.top.windows(answer()), "fetched": NOW})
        _, rows_for = self.top.account_rows(board, NOW, "as listed", 600)
        lines = [self.top.look.ANSI.sub("", line) for line in self.top.table(rows_for, 150)]
        self.assertIn("5 HOURS", lines[0])
        self.assertIn("not signed in: claude-as login me", "\n".join(lines))

    def test_an_unused_five_hour_window_says_so(self):
        cell = self.top.look.ANSI.sub("", self.top.five_hour_cell(None, 4, NOW, False))
        self.assertEqual(cell, "unused")
        spent = {"percent": 9.0, "resets_at": NOW + 3600}
        self.assertTrue(self.top.look.ANSI.sub("", self.top.five_hour_cell(spent, 4, NOW, False)).endswith("9% in 1h00m"))

    def test_orders(self):
        board = self.top.Board()
        board.take(self.home / ".claude", {"usage": {"seven_day": {"percent": 70.0, "resets_at": NOW + 86400}}})
        board.take(self.work, {"usage": {"seven_day": {"percent": 10.0, "resets_at": NOW + 3 * 86400}}})
        entries = board.accounts()
        room = [e[0] for e in self.top.ordered(entries, board, "most room", NOW)]
        self.assertEqual(room, [self.work, self.home / ".claude"])
        soon = [e[0] for e in self.top.ordered(entries, board, "soonest reset", NOW)]
        self.assertEqual(soon, [self.home / ".claude", self.work])


if __name__ == "__main__":
    unittest.main()
