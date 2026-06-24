"""
core/workspace/workflow_runner.py
----------------------------------
Module 3 — Workflow Runner

Chức năng:
  - Tự động mở Google Search với từ khóa mục tiêu
  - Mô phỏng hành vi gõ phím của con người
  - Tìm kiếm và điều hướng đến link mục tiêu
  - Giữ trang mở để người dùng tương tác thủ công
  - Lưu lịch sử chạy vào database
"""

import asyncio
import random
from datetime import datetime
from urllib.parse import quote_plus

from playwright.async_api import BrowserContext, Page, TimeoutError as PlaywrightTimeout

from core.workspace.browser_launcher import BrowserLauncher
from core.workspace.profile_manager import ProfileInfo, ProfileManager
from db.database import get_db_manager
from db.models import WorkflowRun
from utils.logger import get_logger

logger = get_logger(__name__)


class WorkflowRunner:
    """
    Điều phối quy trình tự động hóa trên nhiều Chrome Profile.

    Quy trình cho mỗi profile:
      1. Mở browser với profile đã chỉ định
      2. Điều hướng đến Google Search
      3. Gõ từ khóa với tốc độ mô phỏng con người
      4. Tìm link mục tiêu trong kết quả tìm kiếm
      5. Click và giữ trang để người dùng tương tác
      6. Đóng browser và chuyển sang profile tiếp theo
    """

    # Selector của thanh tìm kiếm Google
    _GOOGLE_SEARCH_INPUT = "textarea[name='q'], input[name='q']"
    # Selector kết quả tìm kiếm (organic results)
    _SEARCH_RESULT_LINKS = "div#search a[href]"
    # Delay giữa các profile (giây)
    _INTER_PROFILE_DELAY = (5, 15)

    def __init__(
        self,
        profile_manager: ProfileManager | None = None,
        browser_launcher: BrowserLauncher | None = None,
    ):
        from config.settings import get_settings, get_yaml_config
        settings = get_settings()
        yaml_cfg = get_yaml_config()

        self._pm = profile_manager or ProfileManager()
        self._launcher = browser_launcher or BrowserLauncher(
            headless=settings.browser_headless,
            timeout=settings.browser_timeout,
        )
        self._db = get_db_manager()
        self._typing_delay = settings.typing_delay_ms

        # Load Google search configuration from config.yaml
        self._GOOGLE_SEARCH_INPUT = yaml_cfg.get(
            "workspace", "selector_search_input",
            default="textarea[name='q'], input[name='q']"
        )
        self._SEARCH_RESULT_LINKS = yaml_cfg.get(
            "workspace", "selector_search_result_links",
            default="div#search a[href]"
        )
        self._NEXT_PAGE_BTN = yaml_cfg.get(
            "workspace", "selector_next_page_btn",
            default="a#pnnext, a[aria-label='Next page']"
        )
        self._max_search_pages = yaml_cfg.get(
            "workspace", "max_search_pages",
            default=5
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run_single(
        self,
        profile_name: str,
        keyword: str,
        target_url_contains: str | None = None,
        hold_seconds: int = 30,
    ) -> WorkflowRun:
        """
        Chạy workflow cho một profile duy nhất.

        Args:
            profile_name: Tên profile đã đăng ký
            keyword: Từ khóa tìm kiếm trên Google
            target_url_contains: Chuỗi con để nhận diện link mục tiêu
                                  (ví dụ: "github.com/myuser")
            hold_seconds: Số giây giữ trang mở để người dùng tương tác

        Returns:
            WorkflowRun record đã lưu vào database
        """
        profile = self._pm.get_profile(profile_name)
        run = self._create_run_record(profile, keyword)

        try:
            target_url = await self._execute_workflow(
                profile=profile,
                keyword=keyword,
                target_url_contains=target_url_contains,
                hold_seconds=hold_seconds,
            )
            run = self._update_run_record(run, status="success", target_url=target_url)
            logger.info(f"[{profile_name}] Workflow hoàn thành ✅")
        except Exception as exc:
            run = self._update_run_record(run, status="failed", error=str(exc))
            logger.error(f"[{profile_name}] Workflow thất bại: {exc}")

        return run

    async def run_batch(
        self,
        profile_names: list[str],
        keyword: str,
        target_url_contains: str | None = None,
        hold_seconds: int = 30,
    ) -> list[WorkflowRun]:
        """
        Chạy workflow tuần tự trên nhiều profiles.
        (Tuần tự để tránh mở nhiều browser cùng lúc)

        Args:
            profile_names: Danh sách tên profiles cần chạy
            keyword: Từ khóa tìm kiếm
            target_url_contains: Chuỗi nhận diện link mục tiêu
            hold_seconds: Số giây giữ trang mở

        Returns:
            Danh sách WorkflowRun records
        """
        results = []
        total = len(profile_names)

        for idx, name in enumerate(profile_names, 1):
            logger.info(f"\n[{idx}/{total}] Bắt đầu profile: '{name}'")
            run = await self.run_single(
                profile_name=name,
                keyword=keyword,
                target_url_contains=target_url_contains,
                hold_seconds=hold_seconds,
            )
            results.append(run)

            # Delay ngẫu nhiên giữa các profile (trừ profile cuối)
            if idx < total:
                delay = random.uniform(*self._INTER_PROFILE_DELAY)
                logger.info(f"Chờ {delay:.1f}s trước profile tiếp theo...")
                await asyncio.sleep(delay)

        return results

    # ------------------------------------------------------------------
    # Core workflow logic
    # ------------------------------------------------------------------

    async def _execute_workflow(
        self,
        profile: ProfileInfo,
        keyword: str,
        target_url_contains: str | None,
        hold_seconds: int,
    ) -> str | None:
        """
        Thực thi toàn bộ quy trình tự động hóa trong một browser context.

        Returns:
            URL của trang đã điều hướng đến (hoặc None nếu không tìm thấy)
        """
        async with self._launcher.launch(profile) as context:
            page = await context.new_page()

            # Bước 1: Mở Google
            await self._navigate_to_google(page)

            # Bước 2: Gõ từ khóa
            await self._type_keyword(page, keyword)

            # Bước 3: Tìm link mục tiêu
            target_url = await self._find_and_navigate(
                page, target_url_contains
            )

            # Bước 4: Giữ trang mở
            if target_url:
                logger.info(
                    f"Đã điều hướng đến: {target_url}\n"
                    f"Giữ trang {hold_seconds}s để người dùng tương tác..."
                )
                await asyncio.sleep(hold_seconds)
            else:
                logger.warning(
                    "Không tìm thấy link mục tiêu. "
                    f"Giữ trang {hold_seconds}s để người dùng tự xử lý..."
                )
                await asyncio.sleep(hold_seconds)

            return target_url

    async def _navigate_to_google(self, page: Page) -> None:
        """Mở trang Google và chờ tải xong."""
        logger.debug("Mở Google Search...")
        await page.goto("https://www.google.com", wait_until="domcontentloaded")
        # Delay ngẫu nhiên mô phỏng thời gian đọc trang
        await self._human_delay(1.0, 2.5)

        # Xử lý popup chấp nhận cookie của Google (nếu xuất hiện)
        try:
            accept_btn = page.locator("button:has-text('Accept all'), button:has-text('Chấp nhận tất cả')")
            if await accept_btn.count() > 0:
                await accept_btn.first.click()
                await self._human_delay(0.5, 1.5)
                logger.debug("Đã chấp nhận cookie Google.")
        except Exception:
            pass  # Không có popup — bỏ qua

    async def _type_keyword(self, page: Page, keyword: str) -> None:
        """
        Gõ từ khóa vào thanh tìm kiếm với tốc độ mô phỏng con người.

        Args:
            page: Playwright Page object
            keyword: Từ khóa cần gõ
        """
        logger.debug(f"Gõ từ khóa: '{keyword}'")

        # Click vào thanh tìm kiếm
        search_input = page.locator(self._GOOGLE_SEARCH_INPUT).first
        await search_input.click()
        await self._human_delay(0.3, 0.8)

        # Gõ từng ký tự với delay ngẫu nhiên
        for char in keyword:
            await search_input.type(char, delay=self._typing_delay + random.randint(-20, 40))

        await self._human_delay(0.5, 1.2)

        # Nhấn Enter để tìm kiếm
        await search_input.press("Enter")
        await page.wait_for_load_state("domcontentloaded")
        await self._human_delay(1.5, 3.0)
        logger.debug("Tìm kiếm đã thực hiện.")

    async def _find_and_navigate(
        self,
        page: Page,
        target_url_contains: str | None,
    ) -> str | None:
        """
        Tìm link mục tiêu trong kết quả tìm kiếm Google (duyệt qua nhiều trang nếu cần) và click vào.

        Nếu target_url_contains là None, dừng lại để người dùng tự chọn.

        Args:
            page: Playwright Page object
            target_url_contains: Chuỗi con để nhận diện link mục tiêu

        Returns:
            URL đã click vào hoặc None
        """
        if not target_url_contains:
            logger.info(
                "Không có target_url_contains. "
                "Người dùng tự chọn link trên trang."
            )
            return None

        from config.settings import get_yaml_config
        yaml_cfg = get_yaml_config()
        skip_domains: list[str] = yaml_cfg.get("workspace", "skip_domains", default=[])
        max_results: int = yaml_cfg.get("workspace", "max_search_results_to_scan", default=30)

        logger.debug(f"Tìm link chứa: '{target_url_contains}'")

        for current_page in range(1, self._max_search_pages + 1):
            logger.info(f"Đang quét trang {current_page}/{self._max_search_pages}...")
            
            # Lấy tất cả link kết quả tìm kiếm
            links = await page.locator(self._SEARCH_RESULT_LINKS).all()

            for link in links[:max_results]:
                try:
                    href = await link.get_attribute("href") or ""

                    # Bỏ qua các domain không mong muốn
                    if any(domain in href for domain in skip_domains):
                        continue

                    # Kiểm tra link có chứa chuỗi mục tiêu không
                    if target_url_contains.lower() in href.lower():
                        logger.info(f"Tìm thấy link mục tiêu ở trang {current_page}: {href}")

                        # Cuộn đến link và click
                        await link.scroll_into_view_if_needed()
                        await self._human_delay(0.5, 1.5)
                        await link.click()
                        await page.wait_for_load_state("domcontentloaded")

                        return page.url

                except Exception as exc:
                    logger.debug(f"Bỏ qua link lỗi: {exc}")
                    continue

            # Nếu chưa tìm thấy và chưa đạt trang tối đa, chuyển sang trang tiếp theo
            if current_page < self._max_search_pages:
                logger.info(f"Không tìm thấy '{target_url_contains}' trên trang {current_page}. Đang chuyển trang...")
                next_page_clicked = await self._go_to_next_page(page)
                if not next_page_clicked:
                    logger.warning("Không tìm thấy nút chuyển trang hoặc lỗi khi chuyển trang. Dừng tìm kiếm.")
                    break
            else:
                logger.warning(f"Đã duyệt hết {self._max_search_pages} trang tìm kiếm mà không tìm thấy link mục tiêu.")

        return None

    async def _go_to_next_page(self, page: Page) -> bool:
        """Chuyển sang trang tiếp theo của Google Search."""
        try:
            next_btn = page.locator(self._NEXT_PAGE_BTN).first
            if await next_btn.count() == 0:
                return False

            await next_btn.click()
            await page.wait_for_load_state("domcontentloaded")
            await self._human_delay(1.5, 3.0)
            return True
        except Exception as exc:
            logger.debug(f"Lỗi khi chuyển trang: {exc}")
            return False

    # ------------------------------------------------------------------
    # Database helpers
    # ------------------------------------------------------------------

    def _create_run_record(self, profile: ProfileInfo, keyword: str) -> WorkflowRun:
        """Tạo bản ghi WorkflowRun mới trong database."""
        with self._db.get_session() as session:
            run = WorkflowRun(
                profile_id=profile.id,
                search_keyword=keyword,
                status="running",
                started_at=datetime.utcnow(),
            )
            session.add(run)
            session.flush()
            # Detach khỏi session để dùng ngoài context
            session.expunge(run)
        return run

    def _update_run_record(
        self,
        run: WorkflowRun,
        status: str,
        target_url: str | None = None,
        error: str | None = None,
    ) -> WorkflowRun:
        """Cập nhật trạng thái WorkflowRun sau khi hoàn thành."""
        with self._db.get_session() as session:
            db_run = session.get(WorkflowRun, run.id)
            if db_run:
                db_run.status = status
                db_run.target_url = target_url
                db_run.error_message = error
                db_run.finished_at = datetime.utcnow()
                session.expunge(db_run)
                return db_run
        return run

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    async def _human_delay(min_sec: float, max_sec: float) -> None:
        """
        Delay ngẫu nhiên mô phỏng thời gian phản ứng của con người.

        Args:
            min_sec: Thời gian tối thiểu (giây)
            max_sec: Thời gian tối đa (giây)
        """
        delay = random.uniform(min_sec, max_sec)
        await asyncio.sleep(delay)
