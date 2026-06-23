"""
tests/test_workspace.py
------------------------
Unit tests cho Module 3: Chrome Multi-Profile Workspace Orchestrator.
Không khởi chạy browser thật — sử dụng mock và SQLite in-memory.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from db.database import DatabaseManager
from db.models import ChromeProfile


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def in_memory_db():
    """Tạo database SQLite in-memory cho mỗi test."""
    db = DatabaseManager(db_url="sqlite:///:memory:")
    db.init_db()
    return db


@pytest.fixture
def profile_manager(in_memory_db, monkeypatch):
    """ProfileManager sử dụng in-memory database."""
    from core.workspace.profile_manager import ProfileManager
    monkeypatch.setattr(
        "core.workspace.profile_manager.get_db_manager",
        lambda: in_memory_db,
    )
    return ProfileManager()


@pytest.fixture
def sample_profile_path(tmp_path):
    """Tạo thư mục giả làm Chrome profile path."""
    profile_dir = tmp_path / "ChromeProfile1"
    profile_dir.mkdir()
    return str(profile_dir)


# ============================================================
# Tests: ProfileManager
# ============================================================

class TestProfileManager:
    def test_add_profile_success(self, profile_manager, sample_profile_path):
        profile = profile_manager.add_profile(
            name="Test-01",
            profile_path=sample_profile_path,
        )
        assert profile.name == "Test-01"
        assert profile.id is not None
        assert profile.is_active is True

    def test_add_profile_with_proxy(self, profile_manager, sample_profile_path):
        proxy = {"server": "1.2.3.4:8080", "username": "user", "password": "pass"}
        profile = profile_manager.add_profile(
            name="Proxy-01",
            profile_path=sample_profile_path,
            proxy_config=proxy,
        )
        assert profile.proxy_config["server"] == "1.2.3.4:8080"

    def test_add_duplicate_name_raises(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("Dup-01", sample_profile_path)
        with pytest.raises(ValueError, match="đã tồn tại"):
            profile_manager.add_profile("Dup-01", sample_profile_path)

    def test_add_invalid_path_raises(self, profile_manager):
        with pytest.raises(ValueError, match="không tồn tại"):
            profile_manager.add_profile("Bad-01", "/nonexistent/path/profile")

    def test_get_profile_success(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("Get-01", sample_profile_path)
        found = profile_manager.get_profile("Get-01")
        assert found.name == "Get-01"

    def test_get_profile_not_found(self, profile_manager):
        with pytest.raises(ValueError, match="Không tìm thấy"):
            profile_manager.get_profile("NonExistent")

    def test_list_profiles_empty(self, profile_manager):
        profiles = profile_manager.list_profiles()
        assert profiles == []

    def test_list_profiles_returns_all(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("List-01", sample_profile_path)
        profile_manager.add_profile("List-02", sample_profile_path)
        profiles = profile_manager.list_profiles()
        assert len(profiles) == 2

    def test_list_profiles_active_only(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("Active-01", sample_profile_path)
        profile_manager.add_profile("Active-02", sample_profile_path)
        profile_manager.deactivate_profile("Active-02")

        active = profile_manager.list_profiles(active_only=True)
        assert len(active) == 1
        assert active[0].name == "Active-01"

    def test_update_proxy(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("Proxy-Update", sample_profile_path)
        updated = profile_manager.update_proxy(
            "Proxy-Update",
            {"server": "9.9.9.9:3128"}
        )
        assert updated.proxy_config["server"] == "9.9.9.9:3128"

    def test_remove_proxy(self, profile_manager, sample_profile_path):
        profile_manager.add_profile(
            "Proxy-Remove", sample_profile_path,
            proxy_config={"server": "1.1.1.1:8080"}
        )
        updated = profile_manager.update_proxy("Proxy-Remove", None)
        assert updated.proxy_config is None

    def test_delete_profile(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("Del-01", sample_profile_path)
        profile_manager.delete_profile("Del-01")
        with pytest.raises(ValueError):
            profile_manager.get_profile("Del-01")

    def test_deactivate_profile(self, profile_manager, sample_profile_path):
        profile_manager.add_profile("Deact-01", sample_profile_path)
        profile_manager.deactivate_profile("Deact-01")
        profile = profile_manager.get_profile("Deact-01")
        assert profile.is_active is False


# ============================================================
# Tests: BrowserLauncher (proxy config parsing)
# ============================================================

class TestBrowserLauncher:
    def test_build_proxy_config_none(self):
        from core.workspace.browser_launcher import BrowserLauncher
        result = BrowserLauncher._build_proxy_config(None)
        assert result is None

    def test_build_proxy_config_empty(self):
        from core.workspace.browser_launcher import BrowserLauncher
        result = BrowserLauncher._build_proxy_config({})
        assert result is None

    def test_build_proxy_config_basic(self):
        from core.workspace.browser_launcher import BrowserLauncher
        result = BrowserLauncher._build_proxy_config({"server": "1.2.3.4:8080"})
        assert result is not None
        assert "http://1.2.3.4:8080" == result["server"]

    def test_build_proxy_config_with_auth(self):
        from core.workspace.browser_launcher import BrowserLauncher
        result = BrowserLauncher._build_proxy_config({
            "server": "1.2.3.4:8080",
            "username": "user",
            "password": "pass",
        })
        assert result["username"] == "user"
        assert result["password"] == "pass"

    def test_build_proxy_config_keeps_scheme(self):
        from core.workspace.browser_launcher import BrowserLauncher
        result = BrowserLauncher._build_proxy_config({"server": "socks5://1.2.3.4:1080"})
        assert result["server"] == "socks5://1.2.3.4:1080"
