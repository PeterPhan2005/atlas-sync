import unittest
from types import SimpleNamespace
from unittest.mock import patch

from assistant import FALLBACK, format_answer, retrieved_urls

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

    @patch("assistant.Path.is_file", return_value=False)
    def test_cloud_only_article(self, _):
        source = SimpleNamespace(title="123.md", text=f"# Guide\n\nArticle URL: {URL}-Guide\n")
        metadata = SimpleNamespace(grounding_chunks=[SimpleNamespace(retrieved_context=source)])
        self.assertEqual(retrieved_urls(metadata), {URL + "-Guide"})
        source.title = "12.md"
        self.assertEqual(retrieved_urls(metadata), set())
        source.title = "../123.md"
        self.assertEqual(retrieved_urls(metadata), set())

    def test_limits(self):
        reply = format_answer("- Step\n" * 6 + f"Article URL: {URL}", {URL})
        self.assertNotIn("- Step", reply)
        self.assertIn(f"Article URL: {URL}", reply)
        sources = {URL + str(n) for n in range(4)}
        self.assertEqual(format_answer("Answer\n" + "\n".join(sources), sources), FALLBACK)
