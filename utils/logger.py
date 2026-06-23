"""
utils/logger.py
---------------
Cấu hình logging chuẩn hóa cho toàn bộ hệ thống.
Sử dụng Rich để hiển thị log đẹp trên terminal.
Ghi log ra file với rotation tự động.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

# Console Rich dùng chung
_console = Console(stderr=True)

# Cache các logger đã tạo để tránh duplicate handlers
_loggers: dict[str, logging.Logger] = {}


def get_logger(name: str) -> logging.Logger:
    """
    Tạo hoặc trả về logger đã tồn tại theo tên module.

    Args:
        name: Tên logger, thường là __name__ của module gọi.

    Returns:
        Logger đã được cấu hình với Rich handler và File handler.

    Ví dụ:
        logger = get_logger(__name__)
        logger.info("Bắt đầu xử lý...")
    """
    if name in _loggers:
        return _loggers[name]

    # Đọc cấu hình từ settings (lazy import để tránh circular)
    try:
        from config.settings import get_settings
        settings = get_settings()
        log_level_str = settings.log_level
        log_file = settings.log_file
    except Exception:
        # Fallback nếu settings chưa sẵn sàng
        log_level_str = "INFO"
        log_file = Path("./logs/gitseo.log")

    log_level = getattr(logging, log_level_str, logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    # Tránh thêm handler trùng lặp
    if logger.handlers:
        _loggers[name] = logger
        return logger

    # --- Handler 1: Rich Console (terminal đẹp) ---
    rich_handler = RichHandler(
        console=_console,
        rich_tracebacks=True,
        tracebacks_show_locals=False,
        show_time=True,
        show_path=True,
        markup=True,
    )
    rich_handler.setLevel(log_level)
    rich_handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))

    # --- Handler 2: File với RotatingFileHandler ---
    log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        filename=log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB mỗi file
        backupCount=5,              # Giữ tối đa 5 file backup
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    logger.addHandler(rich_handler)
    logger.addHandler(file_handler)
    # Không propagate lên root logger để tránh log trùng
    logger.propagate = False

    _loggers[name] = logger
    return logger
