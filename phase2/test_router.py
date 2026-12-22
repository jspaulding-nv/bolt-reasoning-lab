import unittest

from router import choose


class Rules(unittest.TestCase):
    def test_workflows(self):
        self.assertEqual(choose("shift_log_extraction"), "off")
        self.assertEqual(choose("other"), "on")
        self.assertEqual(choose("cleaning_lookup", "R-10", None), "on")
        self.assertEqual(choose("cleaning_lookup", None, []), "clarify")

    def test_exact_match(self):
        doc = dict(unit="R-10", code="RT-03", task="cleaning")

        def lookup(*docs):
            return choose("cleaning_lookup", "R-10", docs)

        self.assertEqual(lookup({}), "on")
        self.assertEqual(lookup(dict(doc, unit="R-100")), "missing")
        self.assertEqual(lookup(dict(doc, task="inspection")), "missing")
        self.assertEqual(lookup(doc, doc), "medium")
        self.assertEqual(lookup(doc, dict(doc, code="RT-19")), "on")


if __name__ == "__main__":
    unittest.main()
