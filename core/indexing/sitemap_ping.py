"""
core/indexing/sitemap_ping.py
------------------------------
Module 4 — Sitemap Pinger

Chức năng:
  - Gửi tín hiệu Ping sitemap.xml tới Google
  - Kích hoạt Googlebot quét lại các trang mới cập nhật
  - Hỗ trợ ping nhiều sitemap cùng lúc
"""

from urllib.parse import quote

from utils.http_client import make_request
from utils.logger import get_logger

logger = get_logger(__name__)


class SitemapPinger:
    """
    Gửi Ping tới Google để thông báo sitemap mới.

    Ví dụ sử dụng:
        pinger = SitemapPinger()
        result = pinger.ping("https://mysite.com/sitemap.xml")
    """

    # Endpoint Google Sitemap Ping
    _GOOGLE_PING_URL = "https://www.google.com/ping"

    def ping(self, sitemap_url: str) -> dict:
        """
        Gửi Ping một sitemap URL tới Google.

        Args:
            sitemap_url: URL đầy đủ của file sitemap.xml
                         (ví dụ: https://mysite.com/sitemap.xml)

        Returns:
            Dict kết quả: {"sitemap_url": ..., "status": ..., "http_code": ...}
        """
        if not sitemap_url.startswith("http"):
            raise ValueError(f"Sitemap URL không hợp lệ: {sitemap_url}")

        logger.info(f"Ping sitemap tới Google: {sitemap_url}")

        response = make_request(
            method="GET",
            url=self._GOOGLE_PING_URL,
            params={"sitemap": sitemap_url},
            timeout=15,
        )

        # Google trả về 200 nếu nhận được ping
        if response.status_code == 200:
            logger.info(f"✅ Google đã nhận ping sitemap: {sitemap_url}")
            return {
                "sitemap_url": sitemap_url,
                "status": "success",
                "http_code": 200,
            }
        else:
            logger.warning(
                f"⚠️  Ping sitemap trả về HTTP {response.status_code}: {sitemap_url}"
            )
            return {
                "sitemap_url": sitemap_url,
                "status": "warning",
                "http_code": response.status_code,
            }

    def ping_batch(self, sitemap_urls: list[str]) -> list[dict]:
        """
        Ping nhiều sitemap URLs cùng lúc.

        Args:
            sitemap_urls: Danh sách URL sitemap cần ping

        Returns:
            Danh sách kết quả cho từng sitemap
        """
        results = []
        for url in sitemap_urls:
            try:
                result = self.ping(url)
                results.append(result)
            except Exception as exc:
                logger.error(f"Lỗi khi ping {url}: {exc}")
                results.append({
                    "sitemap_url": url,
                    "status": "error",
                    "message": str(exc),
                })
        return results

    def ping_with_report(self, sitemap_urls: list[str]) -> None:
        """Ping và in báo cáo kết quả ra console."""
        results = self.ping_batch(sitemap_urls)
        success = sum(1 for r in results if r["status"] == "success")
        failed = len(results) - success

        print(f"\n{'='*50}")
        print(f"  KẾT QUẢ PING SITEMAP")
        print(f"{'='*50}")
        for r in results:
            icon = "✅" if r["status"] == "success" else "❌"
            print(f"  {icon} [{r.get('http_code', '?')}] {r['sitemap_url']}")
        print(f"{'='*50}")
        print(f"  Tổng: {len(results)} | Thành công: {success} | Thất bại: {failed}")
        print(f"{'='*50}\n")
