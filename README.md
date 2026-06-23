# 🚀 GitSEO-GrowthSuite

> **Digital Entity Optimization & Productivity Suite** — Hệ thống tự động hóa tối ưu hóa nội dung GitHub, phân phối bài viết đa nền tảng và quản lý môi trường làm việc Chrome.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

---

## 📦 Tính năng chính

| Mô-đun | Chức năng |
|---|---|
| **Module 1** | AI-Powered On-Page Optimizer (Gemini/OpenAI) |
| **Module 2** | Multi-Platform Syndication Engine (Dev.to / Medium) |
| **Module 3** | Chrome Multi-Profile Workspace Orchestrator |
| **Module 4** | Google Indexing Activator |

---

## 🗂️ Cấu trúc thư mục

```
gitseo_growthsuite/
├── cli/                    # Giao diện dòng lệnh (Click/Typer)
│   ├── __init__.py
│   ├── main.py             # Entry point CLI
│   ├── commands/
│   │   ├── optimizer.py    # CLI commands cho Module 1
│   │   ├── syndication.py  # CLI commands cho Module 2
│   │   ├── workspace.py    # CLI commands cho Module 3
│   │   └── indexing.py     # CLI commands cho Module 4
├── core/                   # Business logic cốt lõi
│   ├── __init__.py
│   ├── optimizer/          # Module 1: AI Optimizer
│   │   ├── __init__.py
│   │   ├── scanner.py      # Content Scanner & Keyword Density
│   │   ├── ai_enricher.py  # Tích hợp Gemini/OpenAI API
│   │   └── readme_builder.py
│   ├── syndication/        # Module 2: Backlink Distributor
│   │   ├── __init__.py
│   │   ├── devto_client.py
│   │   ├── medium_client.py
│   │   └── content_transformer.py
│   ├── workspace/          # Module 3: Chrome Orchestrator
│   │   ├── __init__.py
│   │   ├── profile_manager.py
│   │   ├── browser_launcher.py
│   │   └── workflow_runner.py
│   └── indexing/           # Module 4: Google Indexing
│       ├── __init__.py
│       ├── indexing_api.py
│       └── sitemap_ping.py
├── db/                     # Database layer
│   ├── __init__.py
│   ├── database.py         # SQLite connection & migrations
│   └── models.py           # ORM models
├── config/                 # Cấu hình hệ thống
│   ├── __init__.py
│   ├── settings.py         # Đọc .env và config.yaml
│   └── config.yaml         # File cấu hình mặc định
├── utils/                  # Tiện ích dùng chung
│   ├── __init__.py
│   ├── logger.py           # Logging chuẩn hóa
│   ├── http_client.py      # Wrapper requests với retry
│   └── text_utils.py       # Xử lý văn bản, Markdown
├── tests/                  # Unit & Integration tests
│   ├── __init__.py
│   ├── test_optimizer.py
│   ├── test_syndication.py
│   └── test_workspace.py
├── .env.example            # Mẫu biến môi trường
├── requirements.txt
├── pyproject.toml
└── README.md
```

---

## ⚙️ Cài đặt nhanh

```bash
# 1. Clone repo
git clone https://gitlab.com/minhhk1/gitseo-booster.git
cd gitseo-booster

# 2. Tạo môi trường ảo
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# 3. Cài đặt dependencies
pip install -r requirements.txt

# 4. Cài đặt Playwright browsers
playwright install chromium

# 5. Sao chép và điền cấu hình
cp .env.example .env
# Chỉnh sửa .env với API keys của bạn

# 6. Khởi tạo database
python -m gitseo_growthsuite.db.database init
```

## 🚀 Sử dụng nhanh

```bash
# Module 1: Phân tích và tối ưu README
python -m cli.main optimize scan --url https://github.com/user/repo
python -m cli.main optimize enrich --file README.md --keywords "python,automation,seo"

# Module 3: Quản lý Chrome Profiles
python -m cli.main workspace add-profile --name "Profile1" --path "/path/to/profile"
python -m cli.main workspace run --profile "Profile1" --keyword "python automation tool"
```

## 📄 License

MIT License — xem file [LICENSE](LICENSE) để biết thêm chi tiết.
