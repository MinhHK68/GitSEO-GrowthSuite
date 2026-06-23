"""
core/syndication/medium_client.py
----------------------------------
Module 2 — Medium API Client

Chức năng:
  - Publish bài viết lên Medium qua Integration Token
  - Hỗ trợ tạo draft và publish public
  - Lưu kết quả vào database

API Docs: https://github.com/Medium/medium-api-docs
"""

from datetime import datetime

from core.syndication.content_transformer import ArticlePayload
from db.database import get_db_manager
from db.models import SyndicationArticle
from utils.http_client import make_request, HTTPError
from utils.logger import get_logger

logger = get_logger(__name__)


class MediumClient:
    """
    Client gọi Medium API để publish bài viết.

    Ví dụ sử dụng:
        client = MediumClient(token="your_token")
        result = client.publish(article_payload, publish_status="draft")
    """

    _BASE_URL = "https://api.medium.com/v1"

    def __init__(self, integration_token: str):
        """
        Args:
            integration_token: Medium Integration Token
                               (lấy từ https://medium.com/me/settings)
        """
        if not integration_token:
            raise ValueError(
                "Medium Integration Token không được để trống. "
                "Vui lòng điền MEDIUM_INTEGRATION_TOKEN trong file .env"
            )
        self._headers = {
            "Authorization": f"Bearer {integration_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "GitSEO-GrowthSuite/0.1.0",
        }
        self._db = get_db_manager()
        self._author_id: str | None = None

    def get_author_id(self) -> str:
        """
        Lấy User ID của tài khoản hiện tại (cần thiết để publish).
        Kết quả được cache sau lần gọi đầu tiên.

        Returns:
            Medium User ID dạng string
        """
        if self._author_id:
            return self._author_id

        response = make_request(
            method="GET",
            url=f"{self._BASE_URL}/me",
            headers=self._headers,
        )
        if not response.ok:
            raise HTTPError(
                response.status_code,
                f"Không lấy được thông tin tài khoản Medium: {response.text[:200]}",
                response,
            )

        data = response.json()
        self._author_id = data["data"]["id"]
        logger.debug(f"Medium author ID: {self._author_id}")
        return self._author_id

    def publish(
        self,
        payload: ArticlePayload,
        publish_status: str = "draft",
    ) -> dict:
        """
        Đăng bài viết lên Medium.

        Args:
            payload: ArticlePayload từ ContentTransformer
            publish_status: "draft", "public", hoặc "unlisted"

        Returns:
            Dict chứa thông tin bài viết đã tạo

        Raises:
            HTTPError: Nếu API trả về lỗi
        """
        author_id = self.get_author_id()
        logger.info(f"Publish lên Medium: '{payload.title}' (status={publish_status})")

        # Xây dựng request body theo định dạng Medium API
        post_data = {
            "title": payload.title,
            "contentFormat": "markdown",
            "content": payload.body_markdown,
            "tags": payload.tags[:5],  # Medium giới hạn 5 tags
            "canonicalUrl": payload.canonical_url,
            "publishStatus": publish_status,
        }

        response = make_request(
            method="POST",
            url=f"{self._BASE_URL}/users/{author_id}/posts",
            headers=self._headers,
            json_data=post_data,
        )

        if not response.ok:
            raise HTTPError(
                response.status_code,
                f"Medium API lỗi: {response.text[:300]}",
                response,
            )

        data = response.json()["data"]
        article_id = data.get("id", "")
        article_url = data.get("url", "")

        # Lưu vào database
        self._save_to_db(
            title=payload.title,
            platform_article_id=article_id,
            article_url=article_url,
            source_repo_url=payload.canonical_url,
            status=publish_status,
        )

        logger.info(f"✅ Medium: {publish_status} | ID={article_id} | URL={article_url}")
        return {
            "id": article_id,
            "url": article_url,
            "title": payload.title,
            "status": publish_status,
            "platform": "medium",
        }

    def _save_to_db(
        self,
        title: str,
        platform_article_id: str,
        article_url: str,
        source_repo_url: str,
        status: str,
    ) -> None:
        """Lưu thông tin bài viết vào database."""
        with self._db.get_session() as session:
            record = SyndicationArticle(
                title=title,
                platform="medium",
                platform_article_id=platform_article_id,
                article_url=article_url,
                source_repo_url=source_repo_url,
                status=status,
                published_at=datetime.utcnow() if status == "public" else None,
            )
            session.add(record)
        logger.debug(f"Lưu Medium article vào DB: {platform_article_id}")
