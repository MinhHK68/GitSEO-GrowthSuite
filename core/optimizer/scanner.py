"""
core/optimizer/scanner.py
--------------------------
Module 1 — Content Scanner

Chức năng:
  - Nhận URL GitHub repo hoặc đường dẫn file README.md cục bộ
  - Phân tích cấu trúc Markdown và mật độ từ khóa
  - Trả về báo cáo đầy đủ dưới dạng dataclass
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from utils.http_client import GitHubAPIClient
from utils.logger import get_logger
from utils.text_utils import (
    KeywordAnalysis,
    MarkdownStructure,
    analyze_keyword_density,
    analyze_markdown_structure,
    extract_top_keywords,
)

logger = get_logger(__name__)


@dataclass
class ScanReport:
    """
    Kết quả đầy đủ sau khi quét nội dung README.
    """
    # Nguồn dữ liệu
    source: str                          # URL hoặc đường dẫn file
    raw_content: str                     # Nội dung gốc

    # Cấu trúc Markdown
    structure: MarkdownStructure

    # Phân tích từ khóa mục tiêu
    keyword_analyses: list[KeywordAnalysis] = field(default_factory=list)

    # Top từ xuất hiện nhiều nhất (gợi ý Topics)
    top_keywords: list[tuple[str, int]] = field(default_factory=list)

    # Cảnh báo và gợi ý cải thiện
    warnings: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)

    def summary(self) -> str:
        """Tạo báo cáo dạng text để hiển thị trên CLI."""
        lines = [
            f"\n{'='*60}",
            f"  BÁO CÁO PHÂN TÍCH README",
            f"{'='*60}",
            f"  Nguồn     : {self.source}",
            f"  Tổng từ  : {self.structure.total_words:,}",
            f"  Ký tự    : {self.structure.total_chars:,}",
            f"  H1/H2/H3  : {self.structure.h1_count}/{self.structure.h2_count}/{self.structure.h3_count}",
            f"  Code block: {'Có' if self.structure.has_code_blocks else 'Không'}",
            f"  Links     : {'Có' if self.structure.has_links else 'Không'}",
            f"  Hình ảnh  : {'Có' if self.structure.has_images else 'Không'}",
        ]

        if self.keyword_analyses:
            lines.append(f"\n  PHÂN TÍCH TỪ KHÓA MỤC TIÊU:")
            for ka in self.keyword_analyses:
                status = self._density_status(ka.density_percent)
                lines.append(
                    f"    [{status}] '{ka.keyword}': "
                    f"{ka.count} lần | {ka.density_percent:.2f}%"
                )

        if self.top_keywords:
            lines.append(f"\n  GỢI Ý TOPICS (top 10):")
            for kw, cnt in self.top_keywords[:10]:
                lines.append(f"    - {kw} ({cnt} lần)")

        if self.warnings:
            lines.append(f"\n  CẢNH BÁO:")
            for w in self.warnings:
                lines.append(f"    ⚠️  {w}")

        if self.suggestions:
            lines.append(f"\n  GỢI Ý CẢI THIỆN:")
            for s in self.suggestions:
                lines.append(f"    → {s}")

        lines.append(f"{'='*60}\n")
        return "\n".join(lines)

    @staticmethod
    def _density_status(density: float) -> str:
        """Trả về nhãn trạng thái mật độ từ khóa."""
        if density < 0.5:
            return "❌ QUÁ THẤP"
        elif density < 1.0:
            return "⚠️  THẤP   "
        elif density <= 3.0:
            return "✅ TỐT    "
        else:
            return "⚠️  CAO    "


class ContentScanner:
    """
    Quét và phân tích nội dung README từ nhiều nguồn khác nhau.

    Hỗ trợ:
      - URL GitHub repo công khai (https://github.com/owner/repo)
      - Đường dẫn file README.md cục bộ
      - Nội dung Markdown trực tiếp (string)
    """

    def __init__(self, github_token: str | None = None):
        """
        Args:
            github_token: GitHub PAT để tăng rate limit (tùy chọn).
        """
        self.github_client = GitHubAPIClient(token=github_token)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scan_from_github_url(self, url: str, keywords: list[str]) -> ScanReport:
        """
        Quét README từ URL GitHub repo.

        Args:
            url: URL repo, ví dụ "https://github.com/owner/repo"
            keywords: Danh sách từ khóa mục tiêu cần phân tích

        Returns:
            ScanReport đầy đủ
        """
        owner, repo = self._parse_github_url(url)
        logger.info(f"Quét README từ GitHub: {owner}/{repo}")
        content = self.github_client.get_readme_content(owner, repo)
        return self._build_report(source=url, content=content, keywords=keywords)

    def scan_from_file(self, file_path: str | Path, keywords: list[str]) -> ScanReport:
        """
        Quét README từ file cục bộ.

        Args:
            file_path: Đường dẫn tới file README.md
            keywords: Danh sách từ khóa mục tiêu

        Returns:
            ScanReport đầy đủ
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Không tìm thấy file: {path}")

        logger.info(f"Quét README từ file: {path}")
        content = path.read_text(encoding="utf-8")
        return self._build_report(source=str(path), content=content, keywords=keywords)

    def scan_from_text(self, text: str, keywords: list[str], source: str = "<inline>") -> ScanReport:
        """
        Quét README từ nội dung Markdown trực tiếp.

        Args:
            text: Nội dung Markdown
            keywords: Danh sách từ khóa mục tiêu
            source: Nhãn nguồn (hiển thị trong báo cáo)

        Returns:
            ScanReport đầy đủ
        """
        return self._build_report(source=source, content=text, keywords=keywords)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_report(self, source: str, content: str, keywords: list[str]) -> ScanReport:
        """Xây dựng ScanReport đầy đủ từ nội dung và danh sách từ khóa."""
        structure = analyze_markdown_structure(content)

        # Phân tích từng từ khóa mục tiêu
        keyword_analyses = [
            analyze_keyword_density(content, kw.strip())
            for kw in keywords if kw.strip()
        ]

        # Trích xuất top keywords để gợi ý Topics
        top_keywords = extract_top_keywords(content, top_n=20)

        # Sinh cảnh báo và gợi ý
        warnings, suggestions = self._generate_insights(structure, keyword_analyses)

        return ScanReport(
            source=source,
            raw_content=content,
            structure=structure,
            keyword_analyses=keyword_analyses,
            top_keywords=top_keywords,
            warnings=warnings,
            suggestions=suggestions,
        )

    def _generate_insights(
        self,
        structure: MarkdownStructure,
        keyword_analyses: list[KeywordAnalysis],
    ) -> tuple[list[str], list[str]]:
        """Sinh danh sách cảnh báo và gợi ý cải thiện SEO."""
        warnings: list[str] = []
        suggestions: list[str] = []

        # Kiểm tra cấu trúc heading
        if structure.h1_count == 0:
            warnings.append("Thiếu thẻ H1 (đầu trang).")
            suggestions.append("Thêm 1 thẻ # (H1) làm tiêu đề chính cho README.")
        elif structure.h1_count > 1:
            warnings.append(f"Có {structure.h1_count} thẻ H1 — nên chỉ có 1.")

        if structure.h2_count < 2:
            suggestions.append(
                "Nên có ít nhất 2 thẻ ## (H2) để phân mục nội dung rõ ràng."
            )

        # Kiểm tra độ dài nội dung
        if structure.total_words < 200:
            warnings.append(f"Nội dung quá ngắn ({structure.total_words} từ).")
            suggestions.append(
                "Mở rộng mô tả dự án lên ít nhất 300–500 từ để cải thiện SEO."
            )
        elif structure.total_words < 500:
            suggestions.append(
                f"Nội dung đang có {structure.total_words} từ. "
                "Nên mở rộng lên 500+ từ để tối ưu hóa tốt hơn."
            )

        # Kiểm tra code block
        if not structure.has_code_blocks:
            suggestions.append(
                "Thêm ví dụ code (``` code block ```) để tăng giá trị kỹ thuật."
            )

        # Kiểm tra links
        if not structure.has_links:
            suggestions.append(
                "Thêm liên kết đến documentation, demo hoặc related projects."
            )

        # Kiểm tra mật độ từ khóa
        for ka in keyword_analyses:
            if ka.density_percent < 0.5:
                warnings.append(
                    f"Từ khóa '{ka.keyword}' xuất hiện quá ít ({ka.density_percent:.2f}%)."
                )
                suggestions.append(
                    f"Tăng tần suất sử dụng '{ka.keyword}' trong mô tả và các mục chính."
                )
            elif ka.density_percent > 4.0:
                warnings.append(
                    f"Từ khóa '{ka.keyword}' xuất hiện quá nhiều ({ka.density_percent:.2f}%) "
                    "— có thể bị đánh giá là spam."
                )

        return warnings, suggestions

    @staticmethod
    def _parse_github_url(url: str) -> tuple[str, str]:
        """
        Phân tích URL GitHub để lấy owner và repo name.

        Args:
            url: URL dạng https://github.com/owner/repo

        Returns:
            Tuple (owner, repo)

        Raises:
            ValueError: Nếu URL không hợp lệ
        """
        parsed = urlparse(url)
        # Xóa .git ở cuối nếu có
        path = parsed.path.rstrip("/").removesuffix(".git")
        parts = [p for p in path.split("/") if p]

        if len(parts) < 2:
            raise ValueError(
                f"URL GitHub không hợp lệ: {url}\n"
                "Dạng đúng: https://github.com/owner/repo"
            )

        return parts[0], parts[1]
