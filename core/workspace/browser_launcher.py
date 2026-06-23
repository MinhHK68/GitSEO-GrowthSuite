"""
core/workspace/browser_launcher.py
-----------------------------------
Module 3 — Browser Launcher

Chức năng:
  - Khởi chạy Chromium với persistent context (giữ session/cookie)
  - Hỗ trợ cấu hình proxy riêng cho từng profile
  - Inject các stealth script để giảm khả năng bị phát hiện là bot
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from playwright.async_api import (
    Browser,
    BrowserContext,
    Playwright,
    async_playwright,
)

from core.workspace.profile_manager import ProfileInfo
from utils.logger import get_logger

logger = get_logger(__name__)


class BrowserLauncher:
    """
    Khởi chạy Chromium với Playwright persistent context.

    Sử dụng `launch_persistent_context` để tải đúng profile Chrome
    cùng với toàn bộ cookie, session và extension đã cài đặt.

    Ví dụ sử dụng:
        launcher = BrowserLauncher(headless=False)
        async with launcher.launch(profile_info) as context:
            page = await context.new_page()
            await page.goto("https://google.com")
    """

    # User-Agent mặc định mô phỏng Chrome thật
    _DEFAULT_USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    )

    def __init__(
        self,
        headless: bool = False,
        timeout: int = 30000,
        slow_mo: int = 50,
    ):
        """
        Args:
            headless: Chạy ở chế độ ẩn (True) hay hiển thị (False)
            timeout: Timeout mặc định cho các thao tác (ms)
            slow_mo: Làm chậm mọi thao tác (ms) — giúp trông tự nhiên hơn
        """
        self.headless = headless
        self.timeout = timeout
        self.slow_mo = slow_mo

    @asynccontextmanager
    async def launch(
        self,
        profile: ProfileInfo,
    ) -> AsyncGenerator[BrowserContext, None]:
        """
        Context manager khởi chạy browser với profile chỉ định.
        Tự động đóng browser khi thoát khỏi context.

        Args:
            profile: Thông tin profile cần mở

        Yields:
            BrowserContext đã sẵn sàng sử dụng
        """
        logger.info(f"Khởi chạy browser với profile: '{profile.name}'")

        # Xây dựng cấu hình proxy nếu có
        proxy_config = self._build_proxy_config(profile.proxy_config)

        async with async_playwright() as pw:
            context = await pw.chromium.launch_persistent_context(
                user_data_dir=profile.profile_path,
                headless=self.headless,
                slow_mo=self.slow_mo,
                # Giả lập viewport màn hình thực
                viewport={"width": 1366, "height": 768},
                # User-Agent trông giống trình duyệt thật
                user_agent=self._DEFAULT_USER_AGENT,
                # Locale và timezone Việt Nam
                locale="vi-VN",
                timezone_id="Asia/Ho_Chi_Minh",
                # Cho phép JavaScript
                java_script_enabled=True,
                # Proxy (nếu có)
                proxy=proxy_config,
                # Giả lập các tham số phần cứng để tránh fingerprinting
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-extensions-except=",
                ],
                ignore_default_args=["--enable-automation"],
            )

            # Inject stealth script vào mọi trang mới
            await context.add_init_script(self._get_stealth_script())
            context.set_default_timeout(self.timeout)

            logger.info(f"Browser đã mở thành công: '{profile.name}'")
            try:
                yield context
            finally:
                await context.close()
                logger.info(f"Browser đã đóng: '{profile.name}'")

    @staticmethod
    def _build_proxy_config(proxy_dict: dict | None) -> dict | None:
        """
        Chuyển đổi proxy config từ database sang định dạng Playwright.

        Args:
            proxy_dict: Dict từ database, ví dụ:
                        {"server": "ip:port", "username": "u", "password": "p"}

        Returns:
            Dict theo định dạng Playwright hoặc None nếu không có proxy
        """
        if not proxy_dict or not proxy_dict.get("server"):
            return None

        server = proxy_dict["server"]
        # Đảm bảo có scheme
        if not server.startswith(("http://", "socks5://")):
            server = f"http://{server}"

        config: dict = {"server": server}
        if proxy_dict.get("username"):
            config["username"] = proxy_dict["username"]
        if proxy_dict.get("password"):
            config["password"] = proxy_dict["password"]

        return config

    @staticmethod
    def _get_stealth_script() -> str:
        """
        Trả về JavaScript được inject vào mọi trang để ẩn dấu hiệu automation.
        Ghi đè các thuộc tính mà các trang web dùng để phát hiện Playwright/Selenium.
        """
        return """
        // Ẩn thuộc tính webdriver
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
        });

        // Giả lập plugins của trình duyệt thật
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5],
        });

        // Giả lập ngôn ngữ
        Object.defineProperty(navigator, 'languages', {
            get: () => ['vi-VN', 'vi', 'en-US', 'en'],
        });

        // Xóa dấu hiệu chrome automation
        window.chrome = {
            runtime: {},
        };

        // Giả lập permissions API
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications'
                ? Promise.resolve({ state: Notification.permission })
                : originalQuery(parameters)
        );
        """
