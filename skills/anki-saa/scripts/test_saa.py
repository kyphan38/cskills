import unittest

from saa import answer_html, clean_srt, clean_title, parse, ranges, term_regex

CARD = """## 0007.1 | scenario | secure | iam
Q: What happens?
A: Access is denied.
E: No policy allows it.
S: Lesson 0007
"""


class Saa(unittest.TestCase):
    def test_srt_loses_numbers_and_times(self):
        self.assertEqual(clean_srt("1\n00:00:01,000 --> 00:00:02,000\nHello\n\n2\n00:00:02,000 --> 00:00:03,000\nyou"),
                         "Hello you")

    def test_titles(self):
        self.assertEqual(clean_title("0008_202204UPDATE_DEMO_Creating_it"), "demo creating it")
        self.assertEqual(clean_title("0011_Updated_202204_DEMO_Budget"), "demo budget")
        self.assertEqual(clean_title("0080_ASSOCIATESHARED_SCPs"), "scps")

    def test_ranges(self):
        self.assertEqual(ranges("7-9, 12"), [7, 8, 9, 12])

    def test_good_card(self):
        cards, errors = parse(CARD)
        self.assertEqual(errors, [])
        self.assertEqual(cards[0]["warn"], [])
        self.assertIn("lesson::0007", cards[0]["tags"])

    def test_bad_cards(self):
        self.assertTrue(parse(CARD.replace("secure", "safety"))[1])
        self.assertTrue(parse(CARD + "\n" + CARD)[1])
        self.assertTrue(parse(CARD.replace("S: Lesson 0007\n", ""))[1])
        self.assertIn("yes/no question", parse(CARD.replace("What happens", "Is it ok"))[0][0]["warn"])

    def test_empty_fields_are_errors(self):
        for key in ("Q: What happens?", "A: Access is denied.", "S: Lesson 0007"):
            self.assertTrue(parse(CARD.replace(key, key[:2]))[1])

    def test_words_split_on_semicolon(self):
        self.assertIn("more than 2 entries in V:", parse(CARD + "V: a = 1; b = 2; c = 3\n")[0][0]["warn"])

    def test_term_matches_whole_words(self):
        self.assertFalse(term_regex("ram").search("a diagram"))
        self.assertTrue(term_regex("load balancer").search("two load-balancers"))

    def test_table_keeps_empty_corner_and_skips_divider(self):
        self.assertEqual(answer_html(["| | A | B |", "|---|---|---|", "| x | 1 | 2 |"]),
                         "<table><tr><th></th><th>A</th><th>B</th></tr>"
                         "<tr><td>x</td><td>1</td><td>2</td></tr></table>")

    def test_wrapped_line_and_table_lines(self):
        text = CARD.replace("What happens?", "What\n   happens?").replace("A: Access is denied.", "A:\n| A | B |\n| 1 | 2 |")
        f = parse(text)[0][0]["fields"]
        self.assertEqual(f["Front"], "What happens?")
        self.assertTrue(f["Answer"].startswith("<table>") and f["Answer"].endswith("</table>"))

    def test_dropdown_keeps_code_spaces(self):
        text = CARD.replace("S: L", "X: Policy:\n> {\n>   \"Effect\": \"Deny\"\n>\n> }\nIt is **denied**.\nC: new user\nS: L")
        card = parse(text)[0][0]
        self.assertEqual(card["warn"], [])
        source = card["fields"]["Source"]
        self.assertIn('<div>Policy:</div><pre><code>{\n  "Effect": "Deny"\n\n}</code></pre><div>It is <b>denied</b>.</div>', source)
        self.assertIn("Exam clue", source)
        self.assertTrue(source.endswith("</details>Lesson 0007"))

    def test_dropdown_warnings(self):
        warn = parse(CARD.replace("E: No policy allows it.", "X:\n> " + "x" * 61))[0][0]["warn"]
        self.assertEqual(len(warn), 2)

    def test_table(self):
        self.assertEqual(answer_html(["| A | B |", "| 1 | 2 |"]),
                         "<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>")


if __name__ == "__main__":
    unittest.main()
