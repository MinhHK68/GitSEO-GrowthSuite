"""
tests/test_syndication.py
--------------------------
Unit tests cho Module 2: Multi-Platform Syndication Engine.
"""

import pytest
from unittest.mock import MagicMock, patch

from core.syndication.content_transformer import ContentTransformer, ArticlePayload


# ============================================================
# Fixtures
# ============================================================

SAMPLE_README = """\
# Awesome Python Tool

Một công cụ Python mạnh mẽ để tự động hóa quy trình làm việc.
Hỗ trợ đa nền tảng, dễ cài đặt và mở rộng.

## Tính năng chính

- Tự động hóa hoàn toàn
- Giao diện dòng lệnh đơn giản
- Hỗ trợ proxy và đa tài khoản

## Cài đặt

```bash
pip install awesome-python-tool
```

## License

MIT
"""

SAMPLE_TOPICS = ["python", "automation", "cli", "open-source", "tool"]


# ============================================================
# Tests: ContentTransformer
# ============================================================

class TestContentTransformer:
    def setup_method(self):
        self.transformer = ContentTransformer()
        self.repo_url = "https://github.com/user/awesome-python-tool"
        self.author_url = "https://github.com/user"

    def _transform(self, platform="devto", published=False):
        return self.transformer.transform(
            readme_content=SAMPLE_README,
            repo_url=self.repo_url,
            author_profile_url=self.author_url,
            topics=SAMPLE_TOPICS,
            platform=platform,
        )

    def test_returns_article_payload(self):
        payload = self._transform()
        assert isinstance(payload, ArticlePayload)

    def test_title_extracted_from_h1(self):
        payload = self._transform()
        assert "Awesome Python Tool" in payload.title

    def test_canonical_url_set(self):
        payload = self._transform()
        assert payload.canonical_url == self.repo_url

    def test_body_contains_backlink(self):
        payload = self._transform()
        assert self.repo_url in payload.body_markdown

    def test_body_contains_author_link(self):
        payload = self._transform()
        assert self.author_url in payload.body_markdown

    def test_devto_max_4_tags(self):
        payload = self._transform(platform="devto")
        assert len(payload.tags) <= 4

    def test_medium_max_5_tags(self):
        payload = self._transform(platform="medium")
        assert len(payload.tags) <= 5

    def test_description_not_empty(self):
        payload = self._transform()
        assert len(payload.description) > 0

    def test_description_max_length(self):
        payload = self._transform()
        assert len(payload.description) <= 160

    def test_platform_set_correctly(self):
        devto_payload = self._transform(platform="devto")
        medium_payload = self._transform(platform="medium")
        assert devto_payload.platform == "devto"
        assert medium_payload.platform == "medium"

    def test_extract_title_fallback(self):
        """Nếu không có H1, dùng dòng đầu tiên."""
        no_h1_readme = "Just a paragraph without heading."
        payload = self.transformer.transform(
            readme_content=no_h1_readme,
            repo_url=self.repo_url,
            author_profile_url=self.author_url,
            topics=[],
            platform="devto",
        )
        assert len(payload.title) > 0

    def test_medium_removes_badges(self):
        readme_with_badge = (
            "# Title\n"
            "[![Build](https://img.shields.io/badge/build-passing-green)](https://ci.example.com)\n"
            "\nContent here."
        )
        payload = self.transformer.transform(
            readme_content=readme_with_badge,
            repo_url=self.repo_url,
            author_profile_url=self.author_url,
            topics=[],
            platform="medium",
        )
        # Badge phải bị xóa khỏi nội dung Medium
        assert "shields.io" not in payload.body_markdown

    def test_body_has_outro_section(self):
        payload = self._transform()
        assert "Đóng góp" in payload.body_markdown or "Contributing" in payload.body_markdown


# ============================================================
# Tests: Database models
# ============================================================

class TestDatabaseModels:
    def test_chrome_profile_repr(self):
        from db.models import ChromeProfile
        p = ChromeProfile(name="test", profile_path="/tmp/profile")
        assert "test" in repr(p)

    def test_syndication_article_repr(self):
        from db.models import SyndicationArticle
        a = SyndicationArticle(title="Test Article", platform="devto")
        assert "Test Article" in repr(a)

    def test_indexing_record_repr(self):
        from db.models import IndexingRecord
        r = IndexingRecord(url="https://example.com", response_status=200)
        assert "example.com" in repr(r)
