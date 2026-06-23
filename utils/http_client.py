"""
utils/http_client.py
--------------------
HTTP client wrapper với retry tự động và xử lý lỗi chuẩn hóa.
Sử dụng thư viện `requests` + `tenacity` cho retry logic.
"""

from typing import Any

import requests
from requests import Response, Session
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)

from utils.logger import get_logger

logger = get_logger(__name__)

# Các HTTP status code nên retry
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class HTTPError(Exception):
    """Lỗi HTTP tùy chỉnh với thông tin chi tiết."""

    def __init__(self, status_code: int, message: str, response: Response | None = None):
        self.status_code = status_code
        self.message = message
        self.response = response
        super().__init__(f"HTTP {status_code}: {message}")


class RateLimitError(HTTPError):
    """Lỗi rate limit (HTTP 429)."""
    pass


class GitHubAPIClient:
    """
    Client để gọi GitHub REST API v3.
    Hỗ trợ xác thực bằng Personal Access Token (tùy chọn).
    """

    BASE_URL = "https://api.github.com"

    def __init__(self, token: str | None = None):
        """
        Args:
            token: GitHub Personal Access Token (tùy chọn).
                   Nếu không có, rate limit sẽ thấp hơn (60 req/h).
        """
        self.session = Session()
        self.session.headers.update({
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitSEO-GrowthSuite/0.1.0",
        })
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    @retry(
        retry=retry_if_exception_type(requests.ConnectionError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def get(self, endpoint: str, params: dict | None = None) -> dict:
        """
        Gọi GET request tới GitHub API.

        Args:
            endpoint: Đường dẫn API, ví dụ "/repos/user/repo/readme"
            params: Query parameters tùy chọn

        Returns:
            Dict chứa JSON response

        Raises:
            HTTPError: Khi API trả về lỗi
        """
        url = f"{self.BASE_URL}{endpoint}"
        logger.debug(f"GitHub API GET: {url}")

        response = self.session.get(url, params=params, timeout=30)

        if response.status_code == 429:
            raise RateLimitError(429, "GitHub API rate limit exceeded", response)
        if not response.ok:
            raise HTTPError(
                response.status_code,
                f"GitHub API error: {response.text[:200]}",
                response,
            )

        return response.json()

    def get_readme_content(self, owner: str, repo: str) -> str:
        """
        Lấy nội dung file README.md từ GitHub repo công khai.

        Args:
            owner: Tên chủ sở hữu repo (username hoặc org)
            repo: Tên repository

        Returns:
            Nội dung README dưới dạng plain text (Markdown)
        """
        import base64

        data = self.get(f"/repos/{owner}/{repo}/readme")
        # GitHub trả về nội dung dạng base64
        content_b64 = data.get("content", "")
        # Xóa ký tự newline trong chuỗi base64
        content_b64 = content_b64.replace("\n", "")
        decoded = base64.b64decode(content_b64).decode("utf-8")
        logger.info(f"Đã tải README từ {owner}/{repo} ({len(decoded)} ký tự)")
        return decoded


def make_request(
    method: str,
    url: str,
    headers: dict | None = None,
    json_data: Any = None,
    params: dict | None = None,
    timeout: int = 30,
) -> Response:
    """
    Hàm tiện ích gọi HTTP request đơn giản với retry.

    Args:
        method: "GET", "POST", "PUT", "DELETE"
        url: URL đầy đủ
        headers: HTTP headers
        json_data: Body dạng JSON
        params: Query parameters
        timeout: Timeout tính bằng giây

    Returns:
        requests.Response object
    """
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=True,
    )
    def _do_request() -> Response:
        resp = requests.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=json_data,
            params=params,
            timeout=timeout,
        )
        if resp.status_code in RETRYABLE_STATUS_CODES:
            logger.warning(f"HTTP {resp.status_code} từ {url}, đang retry...")
            resp.raise_for_status()
        return resp

    return _do_request()
