"""
db/database.py
--------------
Quản lý kết nối SQLite và khởi tạo schema database.
Sử dụng SQLAlchemy Core (không dùng ORM nặng) để giữ dependency nhẹ.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from db.models import Base
from utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """
    Quản lý toàn bộ vòng đời database:
    - Khởi tạo engine SQLAlchemy
    - Tạo bảng tự động (auto-migrate)
    - Cung cấp session context manager
    """

    def __init__(self, db_url: str = "sqlite:///./data/gitseo.db"):
        """
        Args:
            db_url: Chuỗi kết nối SQLAlchemy.
                    Mặc định dùng SQLite tại ./data/gitseo.db
        """
        self.db_url = db_url
        # Tạo thư mục data/ nếu chưa tồn tại
        if db_url.startswith("sqlite:///"):
            db_path = Path(db_url.replace("sqlite:///", ""))
            db_path.parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(
            db_url,
            connect_args={"check_same_thread": False},  # Cần thiết cho SQLite
            echo=False,  # Đặt True để debug SQL queries
        )

        # Bật WAL mode cho SQLite để cải thiện hiệu năng đọc/ghi đồng thời
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):
            if isinstance(dbapi_conn, sqlite3.Connection):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

    def init_db(self) -> None:
        """Tạo tất cả bảng dựa trên models đã định nghĩa."""
        logger.info("Khởi tạo database schema...")
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database đã sẵn sàng.")

    def drop_all(self) -> None:
        """Xóa toàn bộ bảng (dùng cho testing)."""
        Base.metadata.drop_all(bind=self.engine)

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager cung cấp SQLAlchemy Session.
        Tự động commit khi thành công, rollback khi có lỗi.

        Cách dùng:
            with db_manager.get_session() as session:
                session.add(some_model)
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as exc:
            session.rollback()
            logger.error(f"Database error, đã rollback: {exc}")
            raise
        finally:
            session.close()

    def health_check(self) -> bool:
        """Kiểm tra kết nối database có hoạt động không."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as exc:
            logger.error(f"Database health check thất bại: {exc}")
            return False


# --- Singleton instance ---
# Được khởi tạo lazy khi settings đã load xong
_db_manager: DatabaseManager | None = None


def get_db_manager() -> DatabaseManager:
    """Trả về singleton DatabaseManager, khởi tạo nếu chưa có."""
    global _db_manager
    if _db_manager is None:
        from config.settings import get_settings
        settings = get_settings()
        _db_manager = DatabaseManager(db_url=settings.database_url)
    return _db_manager
