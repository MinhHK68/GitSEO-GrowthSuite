"""
core/syndication/content_transformer.py
----------------------------------------
Module 2 — Content Transformer

Chức năng:
  - Chuyển đổi README.md đã tối ưu thành bài viết blog kỹ thuật
  - Chèn backlink tự nhiên trỏ về GitHub Profile và Repo
  - Tạo tiêu đề, mô tả ngắn (excerpt) và tags cho bài viết
  - Chuẩn hóa Markdown cho từng nền tảng
"""

import random
import re
from dataclasses import dataclass, field
from typing import Literal

from utils.logger import get_logger
from utils.text_utils import markdown_to_plain_text

logger = get_logger(__name__)

Platform = Literal["devto", "medium"]


@dataclass
class ArticlePayload:
    """Dữ liệu bài viết đã chuẩn bị sẵn sàng để publish."""
    title: str
    body_markdown: str
    tags: list[str]
    description: str          # Mô tả ngắn (excerpt) cho SEO
    canonical_url: str        # URL gốc trỏ về GitHub repo
    platform: Platform
    cover_image_url: str = ""  # URL ảnh bìa (tùy chọn)


class ContentTransformer:
    """
    Biến đổi README.md thành bài viết blog kỹ thuật.

    Quy trình:
      1. Trích xuất tiêu đề từ H1 của README
      2. Tạo phần giới thiệu và backlink tự nhiên
      3. Chèn canonical URL trỏ về GitHub
      4. Chuẩn hóa định dạng theo từng nền tảng
    """

    # Các mẫu anchor text backlink đa dạng để trông tự nhiên
    _BACKLINK_ANCHORS = [
        "Xem source code đầy đủ tại GitHub",
        "GitHub Repository chính thức",
        "Tham khảo thêm tại đây",
        "Open Source — đóng góp trên GitHub",
        "Full source code và documentation",
    ]

    # Template phần giới thiệu bài viết
    _INTRO_TEMPLATE = """\
> Ðây là bài viết kỹ thuật giới thiệu dự án **{title}** — một công cụ mã nguồn mở.
> [{backlink_anchor}]({repo_url}) để xem toàn bộ source code, đóng góp và cập nhật mới nhất.

"""

    # Template phần kết bài
    _OUTRO_TEMPLATE = """\

---

## 🔗 Tài nguyên và Đóng góp

Nếu bạn thấy dự án hữu ích, hãy ⭐ **star** và chia sẻ để ủng hộ!

- 💻 **Source Code**: [{repo_url}]({repo_url})
- 👤 **Tác giả**: [{author_profile_url}]({author_profile_url})
- 🐛 **Báo lỗi / Đề xuất**: Mở Issue trên GitHub
- 🤝 **Đóng góp**: Pull Requests luôn được chào đón

*Bài viết này được tạo tự động bởi [GitSEO-GrowthSuite](https://github.com) — 
đọc bản gốc đầy đủ tại [{repo_url}]({repo_url})*
"""

    def transform(
        self,
        readme_content: str,
        repo_url: str,
        author_profile_url: str,
        topics: list[str],
        platform: Platform,
        publish_status: str = "draft",
    ) -> ArticlePayload:
        """
        Chuyển đổi README thành ArticlePayload sẵn sàng publish.

        Args:
            readme_content: Nội dung README đã tối ưu
            repo_url: URL GitHub repo (dùng làm canonical URL và backlink)
            author_profile_url: URL GitHub profile của tác giả
            topics: Danh sách topics/tags từ AIEnricher
            platform: Nền tảng đích: "devto" hoặc "medium"
            publish_status: "draft" hoặc "public"

        Returns:
            ArticlePayload đã chuẩn bị
        """
        logger.info(f"Chuyển đổi README thành bài viết cho {platform}...")

        title = self._extract_title(readme_content)
        description = self._generate_description(readme_content)
        tags = self._select_tags(topics, platform)
        body = self._build_body(readme_content, title, repo_url, author_profile_url)

        # Chuẩn hóa theo từng nền tảng
        if platform == "medium":
            body = self._adapt_for_medium(body)

        logger.info(f"Bài viết đã chuẩn bị: '{title}' ({len(body)} ký tự)")

        return ArticlePayload(
            title=title,
            body_markdown=body,
            tags=tags,
            description=description,
            canonical_url=repo_url,
            platform=platform,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_title(self, readme: str) -> str:
        """
        Trích xuất tiêu đề từ thẻ H1 đầu tiên của README.
        Nếu không có H1, dùng dòng đầu tiên không rỗng.
        """
        match = re.search(r"^#\s+(.+)$", readme, re.MULTILINE)
        if match:
            # Xóa emoji và ký tự đặc biệt khỏi tiêu đề
            title = re.sub(r"[\U00010000-\U0010ffff]", "", match.group(1)).strip()
            return title or "Open Source Project"
        # Fallback: dòng đầu tiên không rỗng
        for line in readme.split("\n"):
            clean = line.strip().lstrip("#").strip()
            if clean:
                return clean[:100]
        return "Open Source Project"

    def _generate_description(self, readme: str) -> str:
        """
        Tạo mô tả ngắn (150–160 ký tự) từ đoạn văn đầu tiên của README.
        """
        plain = markdown_to_plain_text(readme)
        # Lấy đoạn văn đầu tiên có ít nhất 50 ký tự
        paragraphs = [p.strip() for p in plain.split("\n\n") if len(p.strip()) > 50]
        if paragraphs:
            desc = paragraphs[0][:157]
            if len(paragraphs[0]) > 157:
                desc += "..."
            return desc
        return plain[:157] + ("..." if len(plain) > 157 else "")

    def _select_tags(self, topics: list[str], platform: Platform) -> list[str]:
        """
        Chọn tags phù hợp với giới hạn của từng nền tảng.
        - Dev.to: tối đa 4 tags
        - Medium: tối đa 5 tags
        """
        max_tags = 4 if platform == "devto" else 5
        # Ưu tiên các tags ngắn và phổ biến
        sorted_topics = sorted(topics, key=len)[:max_tags]
        return sorted_topics

    def _build_body(
        self,
        readme: str,
        title: str,
        repo_url: str,
        author_profile_url: str,
    ) -> str:
        """
        Xây dựng nội dung bài viết hoàn chỉnh:
        phần giới thiệu + README gốc + phần kết bài.
        """
        # Chọn anchor text ngẫu nhiên để backlink trông tự nhiên
        anchor = random.choice(self._BACKLINK_ANCHORS)

        intro = self._INTRO_TEMPLATE.format(
            title=title,
            backlink_anchor=anchor,
            repo_url=repo_url,
        )
        outro = self._OUTRO_TEMPLATE.format(
            repo_url=repo_url,
            author_profile_url=author_profile_url,
        )

        # Xóa thẻ H1 gốc khỏi README (vì đã dùng làm title bài viết)
        body_without_h1 = re.sub(r"^#\s+.+\n?", "", readme, count=1, flags=re.MULTILINE)

        return intro + body_without_h1.strip() + outro

    @staticmethod
    def _adapt_for_medium(body: str) -> str:
        """
        Điều chỉnh Markdown cho Medium API.
        Medium không hỗ trợ một số cú pháp Markdown đặc biệt.
        """
        # Xóa badge Markdown (Medium không hiển thị được)
        body = re.sub(r"\[!\[.*?\]\(.*?\)\]\(.*?\)", "", body)
        # Chuyển HTML comments thành khoảng trắng
        body = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
        return body
