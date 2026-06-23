"""
tests/test_optimizer.py
------------------------
Unit tests cho Module 1: AI-Powered On-Page Optimizer.
Không cần API key thật — sử dụng mock.
"""

import pytest
from unittest.mock import MagicMock, patch

from utils.text_utils import (
    count_words,
    analyze_keyword_density,
    analyze_markdown_structure,
    extract_top_keywords,
    markdown_to_plain_text,
)
from core.optimizer.scanner import ContentScanner, ScanReport
from core.optimizer.ai_enricher import AIEnricher, EnrichmentResult


# ============================================================
# Fixtures
# ============================================================

SAMPLE_README = """\
# Python Automation Tool

Một công cụ tự động hóa mạnh mẽ viết bằng Python.

## Tính năng

- Tự động hóa quy trình làm việc
- Hỗ trợ đa nền tảng
- Dễ cài đặt và sử dụng

## Cài đặt

```bash
pip install python-automation-tool
```

## Sử dụng

```python
from automation import Tool
tool = Tool()
tool.run()
```

## License

MIT
"""


# ============================================================
# Tests: text_utils
# ============================================================

class TestCountWords:
    def test_basic_text(self):
        assert count_words("hello world foo bar") == 4

    def test_ignores_code_blocks(self):
        text = "some text\n```\ncode here\n```\nmore text"
        word_count = count_words(text)
        # Chỉ đếm "some text more text"
        assert word_count <= 4

    def test_empty_string(self):
        assert count_words("") == 0

    def test_markdown_syntax_ignored(self):
        text = "# Heading\n**bold** _italic_ [link](url)"
        count = count_words(text)
        assert count > 0


class TestKeywordDensity:
    def test_keyword_found(self):
        text = "python automation python tool python script"
        result = analyze_keyword_density(text, "python")
        assert result.count == 3
        assert result.density_percent > 0

    def test_keyword_not_found(self):
        result = analyze_keyword_density("hello world", "python")
        assert result.count == 0
        assert result.density_percent == 0.0

    def test_case_insensitive(self):
        result = analyze_keyword_density("Python PYTHON python", "python")
        assert result.count == 3

    def test_multi_word_keyword(self):
        text = "python automation is great python automation tool"
        result = analyze_keyword_density(text, "python automation")
        assert result.count == 2

    def test_empty_text(self):
        result = analyze_keyword_density("", "python")
        assert result.total_words == 0
        assert result.density_percent == 0.0


class TestMarkdownStructure:
    def test_heading_counts(self):
        structure = analyze_markdown_structure(SAMPLE_README)
        assert structure.h1_count == 1
        assert structure.h2_count >= 3
        assert structure.h3_count == 0

    def test_detects_code_blocks(self):
        structure = analyze_markdown_structure(SAMPLE_README)
        assert structure.has_code_blocks is True

    def test_no_code_blocks(self):
        structure = analyze_markdown_structure("# Title\n\nJust text here.")
        assert structure.has_code_blocks is False

    def test_detects_links(self):
        text = "# Title\n\n[Click here](https://example.com)"
        structure = analyze_markdown_structure(text)
        assert structure.has_links is True

    def test_word_count_positive(self):
        structure = analyze_markdown_structure(SAMPLE_README)
        assert structure.total_words > 0

    def test_headings_list(self):
        structure = analyze_markdown_structure(SAMPLE_README)
        assert any("Python Automation Tool" in h for h in structure.headings)


class TestExtractTopKeywords:
    def test_returns_list(self):
        result = extract_top_keywords(SAMPLE_README, top_n=10)
        assert isinstance(result, list)
        assert len(result) <= 10

    def test_tuple_format(self):
        result = extract_top_keywords(SAMPLE_README, top_n=5)
        for item in result:
            assert isinstance(item, tuple)
            assert len(item) == 2
            assert isinstance(item[0], str)
            assert isinstance(item[1], int)

    def test_sorted_descending(self):
        result = extract_top_keywords(SAMPLE_README, top_n=10)
        counts = [c for _, c in result]
        assert counts == sorted(counts, reverse=True)


class TestMarkdownToPlainText:
    def test_removes_headings(self):
        result = markdown_to_plain_text("# Title\n## Section")
        assert "#" not in result

    def test_removes_bold(self):
        result = markdown_to_plain_text("**bold text**")
        assert "**" not in result
        assert "bold text" in result

    def test_converts_links(self):
        result = markdown_to_plain_text("[Click here](https://example.com)")
        assert "Click here" in result
        assert "https://example.com" not in result


# ============================================================
# Tests: ContentScanner
# ============================================================

class TestContentScanner:
    def setup_method(self):
        self.scanner = ContentScanner()

    def test_scan_from_text_basic(self):
        report = self.scanner.scan_from_text(
            text=SAMPLE_README,
            keywords=["python", "automation"],
            source="test",
        )
        assert isinstance(report, ScanReport)
        assert report.source == "test"
        assert len(report.keyword_analyses) == 2
        assert report.structure.h1_count == 1

    def test_scan_generates_warnings_for_short_content(self):
        short_text = "# Title\n\nShort."
        report = self.scanner.scan_from_text(short_text, keywords=["python"])
        assert len(report.warnings) > 0

    def test_scan_from_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            self.scanner.scan_from_file("/nonexistent/README.md", keywords=["python"])

    def test_scan_from_file_success(self, tmp_path):
        readme = tmp_path / "README.md"
        readme.write_text(SAMPLE_README, encoding="utf-8")
        report = self.scanner.scan_from_file(readme, keywords=["python"])
        assert report.structure.total_words > 0

    def test_parse_github_url_valid(self):
        owner, repo = ContentScanner._parse_github_url("https://github.com/myuser/myrepo")
        assert owner == "myuser"
        assert repo == "myrepo"

    def test_parse_github_url_with_git_suffix(self):
        owner, repo = ContentScanner._parse_github_url("https://github.com/myuser/myrepo.git")
        assert repo == "myrepo"

    def test_parse_github_url_invalid(self):
        with pytest.raises(ValueError):
            ContentScanner._parse_github_url("https://github.com/onlyone")

    def test_summary_output(self):
        report = self.scanner.scan_from_text(SAMPLE_README, keywords=["python"])
        summary = report.summary()
        assert "BÁO CÁO" in summary
        assert "python" in summary.lower()


# ============================================================
# Tests: AIEnricher (mock AI calls)
# ============================================================

class TestAIEnricher:
    def _make_enricher(self, response_text: str) -> AIEnricher:
        """Tạo AIEnricher với mock provider."""
        mock_provider = MagicMock()
        mock_provider.generate.return_value = response_text
        return AIEnricher(
            primary_provider=mock_provider,
            provider_name="mock",
        )

    def test_enrich_readme_returns_result(self):
        enricher = self._make_enricher("# Optimized README\n\nContent here.")
        result = enricher.enrich_readme(SAMPLE_README, ["python", "automation"])
        assert isinstance(result, EnrichmentResult)
        assert len(result.optimized_readme) > 0

    def test_enrich_uses_provider(self):
        mock_provider = MagicMock()
        mock_provider.generate.return_value = "# Result\n\nContent."
        enricher = AIEnricher(primary_provider=mock_provider, provider_name="mock")
        enricher.enrich_readme(SAMPLE_README, ["python"])
        # generate() phải được gọi ít nhất 2 lần (optimize + topics)
        assert mock_provider.generate.call_count >= 2

    def test_fallback_on_primary_failure(self):
        primary = MagicMock()
        primary.generate.side_effect = Exception("Primary failed")
        fallback = MagicMock()
        fallback.generate.return_value = "# Fallback content"

        enricher = AIEnricher(
            primary_provider=primary,
            fallback_provider=fallback,
            provider_name="mock",
        )
        result = enricher.enrich_readme(SAMPLE_README, ["python"])
        assert "Fallback" in result.optimized_readme
        assert fallback.generate.called

    def test_raises_when_both_fail(self):
        primary = MagicMock()
        primary.generate.side_effect = Exception("Primary failed")
        fallback = MagicMock()
        fallback.generate.side_effect = Exception("Fallback failed")

        enricher = AIEnricher(
            primary_provider=primary,
            fallback_provider=fallback,
            provider_name="mock",
        )
        with pytest.raises(RuntimeError, match="Cả 2 AI provider"):
            enricher.enrich_readme(SAMPLE_README, ["python"])

    def test_parse_topics_clean(self):
        raw = "python\nmachine-learning\nweb-scraping\nautomation\n"
        topics = AIEnricher._parse_topics(raw)
        assert "python" in topics
        assert "machine-learning" in topics
        assert all(len(t) <= 35 for t in topics)

    def test_parse_topics_removes_numbering(self):
        raw = "1. python\n2. automation\n3. web-dev"
        topics = AIEnricher._parse_topics(raw)
        assert "python" in topics
        assert all(not t[0].isdigit() for t in topics)

    def test_parse_topics_max_20(self):
        raw = "\n".join([f"topic-{i}" for i in range(30)])
        topics = AIEnricher._parse_topics(raw)
        assert len(topics) <= 20
