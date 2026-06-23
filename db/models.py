"""
db/models.py
------------
Định nghĩa các ORM models (bảng database) cho toàn bộ hệ thống.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    Text,
    JSON,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class cho tất cả SQLAlchemy models."""
    pass


class ChromeProfile(Base):
    """
    Bảng lưu thông tin các Chrome Profile đã đăng ký.
    Module 3: Chrome Multi-Profile Workspace Orchestrator
    """
    __tablename__ = "chrome_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # Tên định danh thân thiện do người dùng đặt
    name = Column(String(100), nullable=False, unique=True)
    # Đường dẫn tuyệt đối tới thư mục User Data của Chrome
    profile_path = Column(String(500), nullable=False)
    # Cấu hình proxy (JSON): {"server": "ip:port", "username": "...", "password": "..."}
    proxy_config = Column(JSON, nullable=True)
    # Ghi chú tùy chọn
    notes = Column(Text, nullable=True)
    # Trạng thái: active / inactive
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Quan hệ 1-nhiều với WorkflowRun
    workflow_runs = relationship("WorkflowRun", back_populates="profile", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ChromeProfile name={self.name!r} path={self.profile_path!r}>"


class WorkflowRun(Base):
    """
    Lịch sử các lần chạy workflow tự động.
    Module 3: Chrome Multi-Profile Workspace Orchestrator
    """
    __tablename__ = "workflow_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    profile_id = Column(Integer, ForeignKey("chrome_profiles.id"), nullable=False)
    # Từ khóa tìm kiếm đã dùng
    search_keyword = Column(String(500), nullable=False)
    # URL mục tiêu đã tìm thấy và điều hướng đến
    target_url = Column(String(2000), nullable=True)
    # Trạng thái: success / failed / skipped
    status = Column(String(20), default="pending", nullable=False)
    # Thông báo lỗi nếu có
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)

    profile = relationship("ChromeProfile", back_populates="workflow_runs")

    def __repr__(self) -> str:
        return f"<WorkflowRun keyword={self.search_keyword!r} status={self.status!r}>"


class SyndicationArticle(Base):
    """
    Lịch sử phân phối bài viết lên các nền tảng.
    Module 2: Multi-Platform Syndication Engine
    """
    __tablename__ = "syndication_articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # Tiêu đề bài viết
    title = Column(String(500), nullable=False)
    # Nền tảng: "devto" | "medium"
    platform = Column(String(50), nullable=False)
    # ID bài viết trên nền tảng (sau khi publish)
    platform_article_id = Column(String(200), nullable=True)
    # URL bài viết đã publish
    article_url = Column(String(2000), nullable=True)
    # URL GitHub repo nguồn
    source_repo_url = Column(String(2000), nullable=True)
    # Trạng thái: draft / published / failed
    status = Column(String(20), default="draft", nullable=False)
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("platform", "platform_article_id", name="uq_platform_article"),
    )

    def __repr__(self) -> str:
        return f"<SyndicationArticle title={self.title!r} platform={self.platform!r}>"


class IndexingRecord(Base):
    """
    Lịch sử gửi yêu cầu Google Indexing API.
    Module 4: Google Indexing Activator
    """
    __tablename__ = "indexing_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # URL đã gửi yêu cầu index
    url = Column(String(2000), nullable=False)
    # Loại thông báo: "URL_UPDATED" | "URL_DELETED"
    notification_type = Column(String(50), default="URL_UPDATED", nullable=False)
    # HTTP status code từ Google API
    response_status = Column(Integer, nullable=True)
    # Response body từ Google API
    response_body = Column(Text, nullable=True)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<IndexingRecord url={self.url!r} status={self.response_status!r}>"
