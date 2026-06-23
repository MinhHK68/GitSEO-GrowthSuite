"""
utils/text_utils.py
-------------------
Tiện ích xử lý văn bản và Markdown.
Dùng cho Module 1 (phân tích nội dung) và Module 2 (chuyển đổi định dạng).
"""

import re
from collections import Counter
from typing import NamedTuple

from utils.logger import get_logger

logger = get_logger(__name__)


class KeywordAnalysis(NamedTuple):
    """Kết quả phân tích mật độ từ khóa."""
    keyword: str
    count: int
    density_percent: float
    total_words: int


class MarkdownStructure(NamedTuple):
    """Cấu trúc phân tích của file Markdown."""
    h1_count: int
    h2_count: int
    h3_count: int
    total_words: int
    total_chars: int
    has_code_blocks: bool
    has_links: bool
    has_images: bool
    headings: list[str]  # Danh sách tất cả tiêu đề


def count_words(text: str) -> int:
    """
    Đếm số từ trong văn bản (bỏ qua Markdown syntax).

    Args:
        text: Văn bản Markdown hoặc plain text

    Returns:
        Số từ đã đếm
    """
    # Xóa code blocks trước khi đếm
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`]+`", "", text)
    # Xóa Markdown syntax (links, images, bold, italic)
    text = re.sub(r"!?\[([^\]]*?)\]\([^)]*?\)", r"\1", text)
    text = re.sub(r"[*_#>|~\-=+]", " ", text)
    # Tách từ và đếm
    words = [w for w in text.split() if len(w) > 1]
    return len(words)


def analyze_keyword_density(text: str, keyword: str) -> KeywordAnalysis:
    """
    Phân tích mật độ từ khóa trong văn bản.

    Args:
        text: Nội dung văn bản cần phân tích
        keyword: Từ khóa mục tiêu (không phân biệt hoa/thường)

    Returns:
        KeywordAnalysis với count, density_percent, total_words

    Ví dụ:
        result = analyze_keyword_density(readme_text, "python automation")
        print(f"Mật độ: {result.density_percent:.2f}%")
    """
    total_words = count_words(text)
    if total_words == 0:
        return KeywordAnalysis(keyword, 0, 0.0, 0)

    # Tìm kiếm không phân biệt hoa/thường, toàn từ
    pattern = re.compile(re.escape(keyword), re.IGNORECASE)
    matches = pattern.findall(text)
    count = len(matches)

    # Mật độ = (số lần xuất hiện / tổng số từ) * 100
    # Nếu keyword nhiều từ, nhân với số từ trong keyword
    keyword_word_count = len(keyword.split())
    density = (count * keyword_word_count / total_words) * 100

    return KeywordAnalysis(
        keyword=keyword,
        count=count,
        density_percent=round(density, 2),
        total_words=total_words,
    )


def analyze_markdown_structure(markdown_text: str) -> MarkdownStructure:
    """
    Phân tích cấu trúc của file Markdown.

    Args:
        markdown_text: Nội dung file Markdown

    Returns:
        MarkdownStructure với thống kê chi tiết
    """
    lines = markdown_text.split("\n")
    headings = []
    h1 = h2 = h3 = 0

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("### "):
            h3 += 1
            headings.append(stripped)
        elif stripped.startswith("## "):
            h2 += 1
            headings.append(stripped)
        elif stripped.startswith("# "):
            h1 += 1
            headings.append(stripped)

    return MarkdownStructure(
        h1_count=h1,
        h2_count=h2,
        h3_count=h3,
        total_words=count_words(markdown_text),
        total_chars=len(markdown_text),
        has_code_blocks=bool(re.search(r"```", markdown_text)),
        has_links=bool(re.search(r"\[.+?\]\(.+?\)", markdown_text)),
        has_images=bool(re.search(r"!\[.+?\]\(.+?\)", markdown_text)),
        headings=headings,
    )


def extract_top_keywords(text: str, top_n: int = 20) -> list[tuple[str, int]]:
    """
    Trích xuất các từ xuất hiện nhiều nhất trong văn bản.
    Dùng để gợi ý Topics cho GitHub repo.

    Args:
        text: Văn bản cần phân tích
        top_n: Số lượng từ khóa trả về

    Returns:
        Danh sách (từ_khóa, số_lần_xuất_hiện) sắp xếp giảm dần
    """
    # Stopwords tiếng Anh cơ bản
    STOPWORDS = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "can", "this", "that", "these", "those",
        "it", "its", "you", "your", "we", "our", "they", "their", "i", "my",
        "as", "if", "not", "no", "so", "up", "out", "use", "used", "using",
        "also", "more", "all", "any", "each", "how", "what", "when", "where",
    }

    # Xóa Markdown syntax và code blocks
    clean = re.sub(r"```[\s\S]*?```", "", text)
    clean = re.sub(r"`[^`]+`", "", clean)
    clean = re.sub(r"!?\[([^\]]*?)\]\([^)]*?\)", r"\1", clean)
    clean = re.sub(r"[^a-zA-Z0-9\s-]", " ", clean)

    # Tách từ, lọc stopwords và từ quá ngắn
    words = [
        w.lower() for w in clean.split()
        if len(w) > 3 and w.lower() not in STOPWORDS
    ]

    counter = Counter(words)
    return counter.most_common(top_n)


def markdown_to_plain_text(markdown_text: str) -> str:
    """
    Chuyển đổi Markdown sang plain text (xóa syntax).

    Args:
        markdown_text: Nội dung Markdown

    Returns:
        Plain text đã làm sạch
    """
    text = markdown_text
    # Xóa code blocks
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    # Chuyển links thành text
    text = re.sub(r"!?\[([^\]]*?)\]\([^)]*?\)", r"\1", text)
    # Xóa heading markers
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    # Xóa bold/italic
    text = re.sub(r"[*_]{1,3}([^*_]+)[*_]{1,3}", r"\1", text)
    # Xóa horizontal rules
    text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    # Chuẩn hóa khoảng trắng
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
