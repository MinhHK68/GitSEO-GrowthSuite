"""
config/settings.py
------------------
Quản lý toàn bộ cấu hình hệ thống.
Đọc từ file .env (biến môi trường) và config.yaml (cấu hình mặc định).
Sử dụng Pydantic Settings để validate kiểu dữ liệu tự động.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Thư mục gốc của dự án
ROOT_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    """
    Tất cả cấu hình hệ thống được load từ file .env.
    Pydantic tự động validate kiểu dữ liệu và báo lỗi rõ ràng.
    """

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # Bỏ qua các biến .env không khai báo ở đây
    )

    # --- AI Provider ---
    gemini_api_key: str = Field(default="", description="Google Gemini API Key")
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    ai_provider: Literal["gemini", "openai"] = Field(
        default="gemini", description="AI provider mặc định"
    )

    # --- Syndication APIs ---
    devto_api_key: str = Field(default="", description="Dev.to API Key")
    medium_integration_token: str = Field(default="", description="Medium Integration Token")

    # --- Google Service Account ---
    google_service_account_json: Path = Field(
        default=ROOT_DIR / "config" / "service_account.json",
        description="Đường dẫn tới file JSON Service Account của Google",
    )

    # --- Database ---
    database_url: str = Field(
        default=f"sqlite:///{ROOT_DIR}/data/gitseo.db",
        description="Chuỗi kết nối SQLAlchemy",
    )

    # --- Logging ---
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", description="Mức độ log"
    )
    log_file: Path = Field(
        default=ROOT_DIR / "logs" / "gitseo.log",
        description="Đường dẫn file log",
    )

    # --- Playwright / Browser ---
    browser_headless: bool = Field(
        default=False, description="Chạy browser ở chế độ headless"
    )
    browser_timeout: int = Field(
        default=30000, description="Timeout mặc định (milliseconds)"
    )
    typing_delay_ms: int = Field(
        default=80, description="Delay giữa các ký tự khi gõ mô phỏng (ms)"
    )

    @field_validator("log_file", "google_service_account_json", mode="before")
    @classmethod
    def ensure_parent_dir(cls, v: str | Path) -> Path:
        """Tự động tạo thư mục cha nếu chưa tồn tại."""
        path = Path(v)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


class YamlConfig:
    """
    Đọc và cache cấu hình từ file config.yaml.
    Cung cấp truy cập theo dot-notation thông qua dict.
    """

    _instance: "YamlConfig | None" = None
    _data: dict = {}

    def __new__(cls) -> "YamlConfig":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance

    def _load(self) -> None:
        """Load file config.yaml vào bộ nhớ."""
        config_path = ROOT_DIR / "config" / "config.yaml"
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:
                self._data = yaml.safe_load(f) or {}
        else:
            self._data = {}

    def get(self, *keys: str, default=None):
        """
        Lấy giá trị theo chuỗi keys lồng nhau.

        Ví dụ:
            yaml_cfg.get("optimizer", "max_topics_suggestions")  # -> 20
        """
        data = self._data
        for key in keys:
            if not isinstance(data, dict):
                return default
            data = data.get(key, default)
        return data


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Trả về singleton Settings instance (được cache bởi lru_cache)."""
    return Settings()


def get_yaml_config() -> YamlConfig:
    """Trả về singleton YamlConfig instance."""
    return YamlConfig()
