import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.crawler import (
    clean_html,
    collect_news,
    compute_content_hash,
    fetch_rss_feed,
    process_and_save_news,
)


class TestNewsCrawler(unittest.TestCase):
    def test_clean_html_removes_tags_decodes_entities_and_normalizes_spaces(self):
        self.assertEqual(
            clean_html("<p>Банк&nbsp;и <b>бизнес</b></p><script>junk</script>"),
            "Банк и бизнес",
        )

    def test_content_hash_ignores_html_and_case(self):
        first = compute_content_hash("<b>Новости</b>", "Текст&nbsp;статьи")
        second = compute_content_hash("новости", "текст статьи")
        self.assertEqual(first, second)

    def test_rss_parser_extracts_and_cleans_article(self):
        xml = """<?xml version='1.0'?>
        <rss><channel><item><title> &lt;b&gt;Заголовок&lt;/b&gt; </title>
        <description>&lt;p&gt;Текст &amp;amp; детали&lt;/p&gt;</description>
        <link>https://example.org/news/1</link><pubDate>2026-10-26</pubDate>
        </item></channel></rss>""".encode("utf-8")
        response = BytesIO(xml)
        response.__enter__ = lambda: response
        response.__exit__ = lambda *_: None
        with patch("app.services.crawler.urllib.request.urlopen", return_value=response):
            articles = fetch_rss_feed("https://example.org/feed", "Тест")

        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0]["title"], "Заголовок")
        self.assertEqual(articles[0]["text"], "Текст & детали")
        self.assertEqual(articles[0]["url"], "https://example.org/news/1")

    def test_rss_parser_repairs_utf8_with_wrong_legacy_declaration(self):
        # Some feeds label UTF-8 payload bytes as ISO-8859-1 in the XML prolog.
        xml = (
            b"<?xml version='1.0' encoding='ISO-8859-1'?>"
            b"<rss><channel><item><title>\xd0\xa6\xd0\x91 \xd1\x81\xd0\xbe\xd1\x85\xd1\x80\xd0\xb0\xd0\xbd\xd0\xb8\xd0\xbb</title>"
            b"<description>\xd0\xa1\xd1\x82\xd0\xb0\xd0\xb2\xd0\xba\xd1\x83</description></item></channel></rss>"
        )
        response = BytesIO(xml)
        with patch("app.services.crawler.urllib.request.urlopen", return_value=response):
            articles = fetch_rss_feed("https://example.org/feed", "Тест")

        self.assertEqual(articles[0]["title"], "ЦБ сохранил")
        self.assertEqual(articles[0]["text"], "Ставку")

    def test_empty_feed_does_not_insert_demo_fallback_when_disabled(self):
        with patch("app.services.crawler.fetch_rss_feed", return_value=[]):
            self.assertEqual(collect_news(include_fallback=False), [])

    def test_duplicate_articles_are_saved_only_once(self):
        db = Mock()
        db.scalars.return_value.all.return_value = []
        db.execute.return_value.all.return_value = [("crawl-id",)]
        article = {"title": "Одинаковая новость", "text": "Одинаковый текст"}

        result = process_and_save_news(db, [article, article])

        self.assertEqual(result, {"fetched": 2, "inserted": 1, "duplicates_skipped": 1})
        db.execute.assert_called_once()
        statement = str(db.execute.call_args.args[0].compile())
        self.assertIn("content_hash", statement)


if __name__ == "__main__":
    unittest.main()
