import unittest

from assistant import FALLBACK, format_answer

URL = "https://support.optisigns.com/hc/en-us/articles/123"


class AnswerTests(unittest.TestCase):
    def test_download_and_portal_are_not_citations(self):
        text = f"Visit https://app.optisigns.com/ and see [Guide]({URL})."
        self.assertEqual(format_answer(text, {URL}),
                         f"Visit https://app.optisigns.com/ and see Guide.\n\nArticle URL: {URL}")

    def test_unknown_or_missing_source(self):
        for text in ("No such feature.", f"See {URL}4", "Sorry."):
            self.assertEqual(format_answer(text, {URL}), FALLBACK)

    def test_plain_source_once(self):
        text = f"Answer\n\nArticle URL: {URL}"
        self.assertEqual(format_answer(text, {URL}), text)
        self.assertEqual(format_answer(text, set()), FALLBACK)
