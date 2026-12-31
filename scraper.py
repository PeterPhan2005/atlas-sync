"""Fetch published English help articles from Zendesk."""
import json
from urllib.error import HTTPError
from urllib.request import urlopen

BASE = "https://support.optisigns.com/api/v2/help_center/en-us/articles"
PRIORITY = (360051014713, 360016374813)


def get_json(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def fetch_articles(limit=32, *, tracked=()):
    if limit < len(PRIORITY):
        raise ValueError("Limit must include both priority articles")
    articles = {}

    def add(item):
        if item.get("draft") or not all(
            (item.get(field) or "").strip() for field in ("body", "title", "html_url")
        ):
            return
        articles[item["id"]] = item

    for article_id in PRIORITY:
        add(get_json(f"{BASE}/{article_id}.json")["article"])
        if article_id not in articles:
            raise ValueError(f"Missing required article {article_id}")

    url = f"{BASE}.json"
    seen = set()
    while url and len(articles) < limit:
        if url in seen or url.split("?")[0] != f"{BASE}.json":
            raise ValueError(f"Unexpected pagination URL: {url}")
        seen.add(url)
        page = get_json(url)
        for item in page["articles"]:
            add(item)
            if len(articles) == limit:
                break
        url = page.get("next_page")
    if len(articles) < limit:
        raise ValueError(f"Expected {limit} articles, got {len(articles)}")
    # A newer article may push a tracked ID out of the discovery window.
    for article_id in sorted(set(tracked) - articles.keys()):
        try:
            add(get_json(f"{BASE}/{article_id}.json")["article"])
        except HTTPError as error:
            if error.code != 404:
                raise
            print(f"Unavailable article {article_id}, keeping indexed copy")
    return list(articles.values())


if __name__ == "__main__":
    results = fetch_articles()
    for article in results[:2]:
        print(article["title"])
        print("Article URL:", article["html_url"])
    print(f"Fetched {len(results)} unique articles")
