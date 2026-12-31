import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scraper import BASE, PRIORITY, fetch_articles


def article(number, **kwargs):
    return dict(id=number, title="Title", body="Example", html_url="https://example.org", **kwargs)


@patch("scraper.get_json")
class ScraperTests(unittest.TestCase):
    def setUp(self):
        self.initial = [{"article": article(i)} for i in PRIORITY]

    def test_pagination_and_displaced_article(self, fetch):
        next_page = BASE + ".json?page=2"
        fetch.side_effect = self.initial + [
            {"articles": [article(PRIORITY[0]), article(1, draft=True)], "next_page": next_page},
            {"articles": [article(2)]}, {"article": article(3)}]
        rows = fetch_articles(limit=3, tracked={3, PRIORITY[1]})
        self.assertEqual([r["id"] for r in rows], [*PRIORITY, 2, 3])
        fetch.assert_called_with(BASE + "/3.json")

    def test_unavailable_article(self, fetch):
        for status in (404, 503):
            fetch.side_effect = self.initial + [HTTPError(BASE, status, "Error", {}, None)]
            if status == 404:
                self.assertEqual(len(fetch_articles(limit=2, tracked={4})), 2)
            else:
                with self.assertRaises(HTTPError):
                    fetch_articles(limit=2, tracked={4})

    def test_invalid_pagination(self, fetch):
        for url in (BASE + ".json", "https://example.org/"):
            fetch.side_effect = self.initial + [{"articles": [], "next_page": url}]
            with self.assertRaises(ValueError):
                fetch_articles(limit=3)
