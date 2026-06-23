"""
core/indexing/indexing_api.py
------------------------------
Module 4 — Google Indexing API

Chức năng:
  - Xác thực qua Google Service Account (file JSON)
  - Gửi yêu cầu thu thập dữ liệu (URL_UPDATED / URL_DELETED)
  - Quản lý quota hàng ngày (200 URL/ngày)
  - Lưu lịch sử vào database

Docs: https://developers.google.com/search/apis/indexing-api/v3/quickstart
"""

from datetime import datetime
from pathlib import Path
from typing import Literal

from db.database import get_db_manager
from db.models import IndexingRecord
from utils.logger import get_logger

logger = get_logger(__name__)

NotificationType = Literal["URL_UPDATED", "URL_DELETED"]


class GoogleIndexingAPI:
    """
    Wrapper cho Google Indexing API v3.

    Yêu cầu:
      - File JSON Service Account đã được cấp quyền Indexing API
      - Website đã xác minh quyền sở hữu trong Google Search Console

    Ví dụ sử dụng:
        api = GoogleIndexingAPI(service_account_path="./config/service_account.json")
        result = api.notify_url("https://mysite.com/page", "URL_UPDATED")
    """

    _SCOPES = ["https://www.googleapis.com/auth/indexing"]
    _ENDPOINT = "https://indexing.googleapis.com/v3/urlNotifications:publish"

    def __init__(self, service_account_path: str | Path):
        """
        Args:
            service_account_path: Đường dẫn tới file JSON Service Account
        """
        self._sa_path = Path(service_account_path)
        if not self._sa_path.exists():
            raise FileNotFoundError(
                f"Không tìm thấy file Service Account: {self._sa_path}\n"
                "Vui lòng tải file JSON từ Google Cloud Console và đặt vào "
                "config/service_account.json"
            )
        self._credentials = None
        self._db = get_db_manager()

    def _get_credentials(self):
        """
        Lấy Google OAuth2 credentials từ Service Account.
        Cache credentials để tái sử dụng (tự động refresh khi hết hạn).
        """
        if self._credentials and self._credentials.valid:
            return self._credentials

        try:
            from google.oauth2 import service_account
            import google.auth.transport.requests

            self._credentials = service_account.Credentials.from_service_account_file(
                str(self._sa_path),
                scopes=self._SCOPES,
            )
            # Refresh token ngay lập tức
            request = google.auth.transport.requests.Request()
            self._credentials.refresh(request)
            logger.debug("Google credentials đã được refresh.")
        except ImportError:
            raise ImportError(
                "Thiếu thư viện Google Auth. "
                "Chạy: pip install google-auth google-api-python-client"
            )

        return self._credentials

    def notify_url(
        self,
        url: str,
        notification_type: NotificationType = "URL_UPDATED",
    ) -> dict:
        """
        Gửi thông báo đến Google Indexing API cho một URL.

        Args:
            url: URL đầy đủ cần yêu cầu index (phải bắt đầu bằng https://)
            notification_type: "URL_UPDATED" (thêm/cập nhật) hoặc "URL_DELETED" (xóa)

        Returns:
            Dict chứa kết quả từ Google API

        Raises:
            ValueError: Nếu URL không hợp lệ
        """
        if not url.startswith("https://"):
            raise ValueError(
                f"URL phải bắt đầu bằng https://: {url}\n"
                "Google Indexing API chỉ chấp nhận HTTPS."
            )

        logger.info(f"Gửi yêu cầu index: [{notification_type}] {url}")

        credentials = self._get_credentials()

        import requests as req
        response = req.post(
            url=self._ENDPOINT,
            headers={
                "Authorization": f"Bearer {credentials.token}",
                "Content-Type": "application/json",
            },
            json={
                "url": url,
                "type": notification_type,
            },
            timeout=30,
        )

        # Lưu lịch sử bất kể thành công hay thất bại
        self._save_record(url, notification_type, response.status_code, response.text)

        if not response.ok:
            logger.error(f"Google Indexing API lỗi {response.status_code}: {response.text[:200]}")
            return {
                "url": url,
                "status": "error",
                "http_code": response.status_code,
                "message": response.text[:200],
            }

        data = response.json()
        logger.info(f"✅ Google đã nhận yêu cầu index: {url}")
        return {
            "url": url,
            "status": "success",
            "http_code": response.status_code,
            "data": data,
        }

    def notify_batch(
        self,
        urls: list[str],
        notification_type: NotificationType = "URL_UPDATED",
    ) -> list[dict]:
        """
        Gửi yêu cầu index cho nhiều URL cùng lúc.
        Tự động kiểm tra quota (200 URL/ngày).

        Args:
            urls: Danh sách URL cần index
            notification_type: Loại thông báo

        Returns:
            Danh sách kết quả cho từng URL
        """
        from config.settings import get_yaml_config
        yaml_cfg = get_yaml_config()
        daily_quota: int = yaml_cfg.get("indexing", "daily_quota", default=200)

        # Kiểm tra quota hôm nay
        used_today = self._count_today_requests()
        remaining = daily_quota - used_today

        if remaining <= 0:
            logger.warning(f"Quota hàng ngày đã hết ({daily_quota} URL/ngày).")
            return [{"url": u, "status": "skipped", "reason": "quota_exceeded"} for u in urls]

        urls_to_process = urls[:remaining]
        if len(urls) > remaining:
            logger.warning(
                f"Chỉ xử lý {remaining}/{len(urls)} URL do giới hạn quota."
            )

        results = []
        for url in urls_to_process:
            result = self.notify_url(url, notification_type)
            results.append(result)

        logger.info(f"Hoàn thành batch: {len(results)} URL đã gửi.")
        return results

    def _save_record(
        self,
        url: str,
        notification_type: str,
        status_code: int,
        response_body: str,
    ) -> None:
        """Lưu bản ghi lịch sử vào database."""
        with self._db.get_session() as session:
            record = IndexingRecord(
                url=url,
                notification_type=notification_type,
                response_status=status_code,
                response_body=response_body[:1000],  # Giới hạn độ dài
                submitted_at=datetime.utcnow(),
            )
            session.add(record)

    def _count_today_requests(self) -> int:
        """Trả về số URL đã gửi hôm nay."""
        today = datetime.utcnow().date()
        with self._db.get_session() as session:
            count = (
                session.query(IndexingRecord)
                .filter(
                    IndexingRecord.submitted_at >= datetime(today.year, today.month, today.day)
                )
                .count()
            )
        return count
