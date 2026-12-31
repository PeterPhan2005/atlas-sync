import unittest
from unittest.mock import patch

from web import chat


class WebTests(unittest.TestCase):
    @patch("web.ask")
    def test_history_and_sources(self, ask):
        url = "https://support.optisigns.com/hc/en-us/articles/123"
        ask.return_value = "Answer\n\nArticle URL: " + url
        result = chat(None, "store", [{"role": role, "text": "message"}
                                      for role in ("user", "assistant", "user")])
        self.assertEqual(result["reply"], "Answer")
        self.assertEqual(result["sources"][0]["url"], url)
        self.assertEqual(ask.call_args.args[3][1].role, "model")

    def test_invalid_chat(self):
        for messages in ([], None, [{"role": "system", "text": "x"}],
                         [{"role": "user", "text": "x" * 2001}]):
            with self.assertRaises(ValueError):
                chat(None, "store", messages)
