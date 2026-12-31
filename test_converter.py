import unittest
from converter import to_markdown


class ConverterTests(unittest.TestCase):
    def test_formatting_and_cleanup(self):
        result = to_markdown({
            "id": 1, "title": "Guide", "html_url": "https://example.org/guide",
            "body": """<nav>Menu</nav><div class="ad">Promo</div>
            <h2>Setup</h2><a href="../help">Help</a>
            <pre><code>if x &lt; y:
    print(x)</code></pre>""",
        })
        self.assertIn("## Setup", result)
        self.assertIn("[Help](../help)", result)
        self.assertIn("```\nif x < y:\n    print(x)\n```", result)
        self.assertNotIn("Menu", result)
        self.assertNotIn("Promo", result)

    def test_named_anchor(self):
        result = to_markdown(dict(title="Guide", html_url="https://example.org",
            body='<a href="#Setup">Start</a><a name="Setup"></a><h2>Setup</h2>'))
        self.assertIn("[Start](#Setup)", result)
        self.assertIn('<a id="Setup"></a>', result)
