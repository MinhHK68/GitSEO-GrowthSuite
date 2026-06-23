"""
core/workspace/profile_manager.py
----------------------------------
Module 3 — Profile Manager

Chức năng:
  - CRUD (thêm, sửa, xóa, liệt kê) các Chrome Profile trong SQLite
  - Validate đường dẫn profile tồn tại trên đĩa
  - Quản lý cấu hình proxy riêng cho từng profile
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from db.database import get_db_manager
from db.models import ChromeProfile
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ProfileInfo:
    """DTO đơn giản để truyền thông tin profile giữa các layer."""
    id: int
    name: str
    profile_path: str
    proxy_config: Optional[dict]
    notes: Optional[str]
    is_active: bool

    @classmethod
    def from_orm(cls, obj: ChromeProfile) -> "ProfileInfo":
        return cls(
            id=obj.id,
            name=obj.name,
            profile_path=obj.profile_path,
            proxy_config=obj.proxy_config,
            notes=obj.notes,
            is_active=obj.is_active,
        )


class ProfileManager:
    """
    Quản lý danh sách Chrome Profile được lưu trong SQLite.

    Ví dụ sử dụng:
        pm = ProfileManager()
        pm.add_profile(
            name="Work-Account",
            profile_path="/home/user/.config/google-chrome/Profile 1",
            proxy_config={"server": "192.168.1.1:8080"}
        )
        profiles = pm.list_profiles()
    """

    def __init__(self):
        self._db = get_db_manager()
        # Đảm bảo bảng đã tồn tại
        self._db.init_db()

    # ------------------------------------------------------------------
    # CRUD Operations
    # ------------------------------------------------------------------

    def add_profile(
        self,
        name: str,
        profile_path: str,
        proxy_config: Optional[dict] = None,
        notes: Optional[str] = None,
    ) -> ProfileInfo:
        """
        Đăng ký một Chrome Profile mới.

        Args:
            name: Tên định danh duy nhất (ví dụ: "Account-VN-01")
            profile_path: Đường dẫn tuyệt đối tới thư mục User Data Chrome
            proxy_config: Dict cấu hình proxy, ví dụ:
                          {"server": "ip:port", "username": "u", "password": "p"}
            notes: Ghi chú tùy chọn

        Returns:
            ProfileInfo của profile vừa tạo

        Raises:
            ValueError: Nếu tên đã tồn tại hoặc đường dẫn không hợp lệ
        """
        # Validate đường dẫn
        path = Path(profile_path)
        if not path.exists():
            raise ValueError(
                f"Đường dẫn profile không tồn tại: {profile_path}\n"
                "Hãy kiểm tra lại đường dẫn thư mục Chrome User Data."
            )
        if not path.is_dir():
            raise ValueError(f"Profile path phải là thư mục, không phải file: {profile_path}")

        with self._db.get_session() as session:
            # Kiểm tra tên trùng
            existing = session.query(ChromeProfile).filter_by(name=name).first()
            if existing:
                raise ValueError(f"Profile tên '{name}' đã tồn tại.")

            profile = ChromeProfile(
                name=name,
                profile_path=str(path.resolve()),
                proxy_config=proxy_config,
                notes=notes,
                is_active=True,
            )
            session.add(profile)
            session.flush()  # Lấy ID trước khi commit
            result = ProfileInfo.from_orm(profile)

        logger.info(f"Profile đã thêm: '{name}' → {profile_path}")
        return result

    def get_profile(self, name: str) -> ProfileInfo:
        """
        Lấy thông tin profile theo tên.

        Args:
            name: Tên profile cần tìm

        Returns:
            ProfileInfo tương ứng

        Raises:
            ValueError: Nếu không tìm thấy profile
        """
        with self._db.get_session() as session:
            profile = session.query(ChromeProfile).filter_by(name=name).first()
            if not profile:
                raise ValueError(
                    f"Không tìm thấy profile '{name}'. "
                    "Dùng lệnh 'workspace list' để xem danh sách."
                )
            return ProfileInfo.from_orm(profile)

    def list_profiles(self, active_only: bool = False) -> list[ProfileInfo]:
        """
        Liệt kê tất cả profiles đã đăng ký.

        Args:
            active_only: Nếu True, chỉ trả về các profile đang active

        Returns:
            Danh sách ProfileInfo
        """
        with self._db.get_session() as session:
            query = session.query(ChromeProfile)
            if active_only:
                query = query.filter_by(is_active=True)
            profiles = query.order_by(ChromeProfile.created_at).all()
            return [ProfileInfo.from_orm(p) for p in profiles]

    def update_proxy(
        self,
        name: str,
        proxy_config: Optional[dict],
    ) -> ProfileInfo:
        """
        Cập nhật cấu hình proxy cho profile.

        Args:
            name: Tên profile cần cập nhật
            proxy_config: Cấu hình proxy mới. Truyền None để xóa proxy.

        Returns:
            ProfileInfo đã cập nhật
        """
        with self._db.get_session() as session:
            profile = session.query(ChromeProfile).filter_by(name=name).first()
            if not profile:
                raise ValueError(f"Không tìm thấy profile '{name}'.")
            profile.proxy_config = proxy_config
            result = ProfileInfo.from_orm(profile)

        action = "Cập nhật" if proxy_config else "Xóa"
        logger.info(f"{action} proxy cho profile '{name}'.")
        return result

    def deactivate_profile(self, name: str) -> None:
        """Vô hiệu hóa profile (không xóa khỏi database)."""
        with self._db.get_session() as session:
            profile = session.query(ChromeProfile).filter_by(name=name).first()
            if not profile:
                raise ValueError(f"Không tìm thấy profile '{name}'.")
            profile.is_active = False
        logger.info(f"Profile '{name}' đã bị vô hiệu hóa.")

    def delete_profile(self, name: str) -> None:
        """Xóa vĩnh viễn profile khỏi database."""
        with self._db.get_session() as session:
            profile = session.query(ChromeProfile).filter_by(name=name).first()
            if not profile:
                raise ValueError(f"Không tìm thấy profile '{name}'.")
            session.delete(profile)
        logger.info(f"Profile '{name}' đã bị xóa.")

    def print_table(self, profiles: Optional[list[ProfileInfo]] = None) -> None:
        """In danh sách profiles dưới dạng bảng đẹp."""
        from rich.console import Console
        from rich.table import Table

        if profiles is None:
            profiles = self.list_profiles()

        console = Console()
        table = Table(title="Chrome Profiles đã đăng ký", show_lines=True)
        table.add_column("ID", style="dim", width=5)
        table.add_column("Tên", style="cyan", min_width=15)
        table.add_column("Đường dẫn", style="white", min_width=30)
        table.add_column("Proxy", style="yellow", min_width=15)
        table.add_column("Trạng thái", justify="center", min_width=10)
        table.add_column("Ghi chú", style="dim")

        for p in profiles:
            proxy_str = p.proxy_config.get("server", "N/A") if p.proxy_config else "—"
            status = "[green]✅ Active[/green]" if p.is_active else "[red]❌ Inactive[/red]"
            table.add_row(
                str(p.id),
                p.name,
                p.profile_path,
                proxy_str,
                status,
                p.notes or "",
            )

        console.print(table)
