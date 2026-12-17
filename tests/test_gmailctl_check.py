import importlib.machinery
import importlib.util
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOADER = importlib.machinery.SourceFileLoader("gmailctl_check", str(ROOT / "bin" / "gmailctl-check"))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
MODULE = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(MODULE)
expansion = MODULE.expansion


def pairs(n):
    return " ".join(f'(from:a{i}@example.com subject:"x {i}")' for i in range(n))


class ExpansionTests(unittest.TestCase):
    # Each case below was measured against real Gmail delivery in December
    # 2026 (probe filters + self-addressed mail): "fires" means Gmail applied
    # the filter to the incoming message.

    def test_plain_terms(self):
        self.assertEqual(expansion('subject:token'), 1)
        self.assertEqual(expansion('from:"vercel[bot]" subject:x'), 1)

    def test_long_flat_lists_stay_at_one(self):  # 2,000 characters, fires
        filler = " ".join(f'subject:"filler {i}"' for i in range(80))
        self.assertEqual(expansion(f"subject:t -{{{filler}}}"), 1)
        self.assertEqual(expansion(f"{{subject:t {filler}}}"), 81)

    def test_negated_pairs_double_per_pair(self):
        self.assertEqual(expansion(f"subject:t -{{{pairs(8)}}}"), 256)  # fires
        self.assertEqual(expansion(f"subject:t -{{{pairs(9)}}}"), 512)  # never fires
        self.assertEqual(expansion(f"subject:t -{{{pairs(11)}}}"), 2048)  # never fires

    def test_separate_negations_expand_the_same(self):  # never fires
        separate = " ".join(f'-(from:a{i}@example.com subject:"x {i}")' for i in range(11))
        self.assertEqual(expansion("subject:t " + separate), 2048)

    def test_negation_inside_a_negated_group(self):  # fires
        self.assertEqual(expansion('subject:t -{(subject:"a" -from:x@y.z) subject:"b"}'), 2)

    def test_operator_groups(self):
        self.assertEqual(expansion('subject:{a b "c d"}'), 3)
        self.assertEqual(expansion("subject:(statement OR payment OR AutoPay)"), 3)
        self.assertEqual(expansion("-subject:(You made the sale)"), 4)

    def test_or_keyword_binds_neighbours(self):
        self.assertEqual(expansion("a b OR c d"), 2)

    def test_unbalanced_query_is_an_error(self):
        with self.assertRaises(ValueError):
            expansion("{subject:a")


class FilterQueryTests(unittest.TestCase):
    def test_fields_and_escaping(self):
        self.assertEqual(MODULE.filter_query({"from": "a@b.c"}), "from:a@b.c")
        self.assertEqual(MODULE.filter_query({"subject": "two words"}), 'subject:"two words"')
        self.assertEqual(MODULE.filter_query({"from": "*@x.com -y@x.com", "isEscaped": True}),
                         "from:(*@x.com -y@x.com)")

    def test_operators(self):
        spec = {"and": [{"from": "a@b.c"}, {"not": {"or": [{"subject": "x"}, {"subject": "y"}]}}]}
        self.assertEqual(expansion(MODULE.filter_query(spec)), 1)


class MainTests(unittest.TestCase):
    def run_main(self, rules, *args):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.jsonnet"
            path.write_text("// comment\n" + json.dumps({"version": "v1alpha3", "rules": rules}))
            out = StringIO()
            with redirect_stdout(out):
                code = MODULE.main(["gmailctl-check", str(path), *args])
            return code, out.getvalue()

    def test_passes_a_clean_config(self):
        code, out = self.run_main([{"filter": {"query": "subject:x"}, "actions": {"archive": True}}])
        self.assertEqual(code, 0)
        self.assertIn("1 rules, largest expansion 1, 0 over 128", out)

    def test_flags_a_rule_gmail_will_skip(self):
        rules = [{"filter": {"query": f"subject:t -{{{pairs(9)}}}"}, "actions": {"labels": ["L"]}}]
        code, out = self.run_main(rules)
        self.assertEqual(code, 1)
        self.assertIn("OVER", out)
        self.assertIn("512", out)

    def test_custom_limit(self):
        rules = [{"filter": {"query": f"subject:t -{{{pairs(3)}}}"}, "actions": {}}]
        self.assertEqual(self.run_main(rules, "--max", "4")[0], 1)
        self.assertEqual(self.run_main(rules, "--max", "8")[0], 0)


if __name__ == "__main__":
    unittest.main()
