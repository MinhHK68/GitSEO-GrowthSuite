"""
core/syndication/devto_client.py
---------------------------------
Module 2 — Dev.to API Client

Chức năng:
  - Publish bài viết lên Dev.to qua API chính thức
  - Hỗ trợ tạo draft và publish public
  - Lưu kết quả vào database

API Docs: https://developers.forem.com/api/v1
"""

from datetime import datetime

from core.syndication.content_transformer import ArticlePayload
from db.database import get_db_manager
from db.models import SyndicationArticle
from utils.http_client import make_request, HTTPError
from utils.logger import get_logger

logger = get_logger(__name__)


class DevToClient:
    """
    Client gọi Dev.to API để publish bài viết.

    Ví dụ sử dụng:
        client = DevToClient(api_key="your_key")
        result = client.publish(article_payload, published=False)
        print(result["url"])
    """

    _BASE_URL = "https://dev.to/api"

    def __init__(self, api_key: str):
        """
        Args:
            api_key: Dev.to API Key (lấy từ https://dev.to/settings/extensions)
        """
        if not api_key:
            raise ValueError(
                "Dev.to API key không được để trống. "
                "Vui lòng điền DEVTO_API_KEY trong file .env"
            )
        self._headers = {
            "api-key": api_key,
            "Content-Type": "application/json",
            "User-Agent": "GitSEO-GrowthSuite/0.1.0",
        }
        self._db = get_db_manager()

    def publish(
        self,
        payload: ArticlePayload,
        published: bool = False,
    ) -> dict:
        """
        Đăng bài viết lên Dev.to.

        Args:
            payload: ArticlePayload từ ContentTransformer
            published: True = public, False = draft

        Returns:
            Dict chứa thông tin bài viết đã tạo:
            {"id": ..., "url": ..., "title": ..., "status": ...}

        Raises:
            HTTPError: Nếu API trả về lỗi
        """
        logger.info(f"Publish lên Dev.to: '{payload.title}' (published={published})")

        # Xây dựng request body theo định dạng Dev.to API
        article_data = {
            "article": {
                "title": payload.title,
                "body_markdown": payload.body_markdown,
                "published": published,
                "tags": payload.tags[:4],  # Dev.to giới hạn 4 tags
                "description": payload.description,
                "canonical_url": payload.canonical_url,
            }
        }

        if payload.cover_image_url:
            article_data["article"]["main_image"] = payload.cover_image_url

        response = make_request(
            method="POST",
            url=f"{self._BASE_URL}/articles",
            headers=self._headers,
            json_data=article_data,
        )

        if not response.ok:
            raise HTTPError(
                response.status_code,
                f"Dev.to API lỗi: {response.text[:300]}",
                response,
            )

        data = response.json()
        article_id = str(data.get("id", ""))
        article_url = data.get("url", "")
        status = "published" if published else "draft"

        # Lưu vào database
        self._save_to_db(
            title=payload.title,
            platform_article_id=article_id,
            article_url=article_url,
            source_repo_url=payload.canonical_url,
            status=status,
        )

        logger.info(f"✅ Dev.to: {status} | ID={article_id} | URL={article_url}")
        return {
            "id": article_id,
            "url": article_url,
            "title": payload.title,
            "status": status,
            "platform": "devto",
        }

    def get_my_articles(self, per_page: int = 30) -> list[dict]:
        """
        Lấy danh sách bài viết của tài khoản hiện tại.

        Args:
            per_page: Số bài viết mỗi trang (tối đa 1000)

        Returns:
            Danh sách dict thông tin bài viết
        """
        response = make_request(
            method="GET",
            url=f"{self._BASE_URL}/articles/me/all",
            headers=self._headers,
            params={"per_page": per_page},
        )
        response.raise_for_status()
        return response.json()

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
                platform="devto",
                platform_article_id=platform_article_id,
                article_url=article_url,
                source_repo_url=source_repo_url,
                status=status,
                published_at=datetime.utcnow() if status == "published" else None,
            )
            session.add(record)
        logger.debug(f"Lưu Dev.to article vào DB: {platform_article_id}")
