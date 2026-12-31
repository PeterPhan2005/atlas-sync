"""Convert Zendesk article bodies to Markdown for retrieval."""
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

from scraper import fetch_articles


class ArticleConverter(MarkdownConverter):
    def convert_a(self, el, text, parent_tags):
        # Zendesk tables of contents often point to empty named anchors.
        anchor = el.get("name") or el.get("id")
        prefix = f'<a id="{escape(anchor)}"></a>' if anchor else ""
        return prefix + super().convert_a(el, text, parent_tags)


def to_markdown(article):
    soup = BeautifulSoup(article["body"], "html.parser")
    for node in soup.select("nav, script, style, noscript, .ad, .advertisement, [role=navigation]"):
        node.decompose()
    for node in soup.select("h1[id], h2[id], h3[id], h4[id], h5[id], h6[id]"):
        if soup.find("a", href="#" + node["id"]):
            node.insert_before(soup.new_tag("a", id=node["id"]))
    converter = ArticleConverter(heading_style="ATX", bullets="-", escape_underscores=False)
    body = converter.convert_soup(soup).strip()
    if not body:
        raise ValueError(f"Empty article {article['id']}")
    return f"# {article['title']}\n\nArticle URL: {article['html_url']}\n\n{body}\n"


def export_articles(articles, directory=Path("data")):
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for article in articles:
        path = directory / f"{article['id']}.md"
        path.write_text(to_markdown(article), encoding="utf-8")
        paths.append(path)
    return paths


if __name__ == "__main__":
    articles = fetch_articles()
    print(f"Fetched {len(articles)} unique articles")
    files = export_articles(articles)
    print(f"Saved {len(files)} Markdown files in data/")
    print("YouTube guide:", files[0])
