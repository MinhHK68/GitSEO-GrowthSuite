# 🚀 GitSEO-GrowthSuite
### *The Ultimate AI-Powered SEO Booster & Automation Suite for Developers*

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Playwright](https://img.shields.io/badge/Playwright-Supported-green.svg?logo=playwright)](https://playwright.dev)
[![Gemini](https://img.shields.io/badge/Gemini-2.5--Flash-orange.svg?logo=google-gemini)](https://deepmind.google/technologies/gemini/)

**GitSEO-GrowthSuite** là bộ công cụ tối ưu hóa SEO và tự động hóa lưu lượng truy cập toàn diện. Giúp nâng tầm độ nhận diện các dự án phần mềm của bạn trên Google Search bằng trí tuệ nhân tạo (AI) cùng các kỹ thuật nâng cao CTR tự động một cách thông minh và an toàn.

---

## 🔥 Tính Năng Nổi Bật

```mermaid
graph TD
    A[Dự án / Website] --> B(Module 1: AI Optimizer)
    B -->|Tối ưu On-Page| C[README.md & Sitemap.xml]
    C --> D(Module 2: Multi-Platform Syndication)
    C --> E(Module 4: Google Indexing Activator)
    D -->|Khai thác Backlink| F[Dev.to / Medium / Blogs]
    E -->|Kích hoạt Crawl nhanh| G[Google Search Console]
    G --> H(Module 3: Chrome CTR Simulator)
    H -->|Mô phỏng Tìm kiếm / Click| I[Top 1 Google Search]
```

### 1. 🤖 Module 1: AI On-Page Optimizer
* **Phân tích mật độ từ khóa**: Quét cấu trúc trang, tính toán tần suất từ khóa mục tiêu để đảm bảo tối ưu hóa On-page không bị phạt spam.
* **Tái cấu trúc README tự động**: Sử dụng **Gemini 2.5 Flash** để viết lại tiêu đề, mô tả, nội dung, chèn từ khóa và định dạng Markdown chuẩn SEO thu hút lượt đọc.

### 2. 📡 Module 2: Multi-Platform Syndication Engine
* **Phân phối chéo bài viết**: Tự động chuyển đổi tài liệu kỹ thuật/README thành bài viết blog chất lượng cao.
* **Tự động đăng bài (Syndicate)**: Đăng trực tiếp lên các nền tảng mạng xã hội kỹ thuật lớn như **Dev.to** (và hỗ trợ Medium).
* **Backlink sạch & Canonical**: Chèn thẻ liên kết ngược tự nhiên và thẻ canonical trỏ ngược về kho mã nguồn của bạn để tối ưu SEO.

### 3. ⚙️ Module 3: Chrome Multi-Profile Workspace Orchestrator
* **Mô phỏng hành vi tự nhiên**: Sử dụng **Playwright** điều khiển trình duyệt thật (Chrome/Brave), mô phỏng thao tác di chuột, gõ phím ngẫu nhiên của con người.
* **Tự động phân trang Google Search**: Vượt qua trang 1, tự động chuyển trang tìm kiếm liên tục (lên đến 5 trang) để tìm và click chính xác website mục tiêu của bạn.
* **Tăng CTR an toàn**: Khớp vân tay trình duyệt (User-Agent, Viewport, Cookies) qua các profile có sẵn giúp tăng lượng click tự nhiên một cách an toàn.

### 4. 🔍 Module 4: Google Indexing Activator
* **Google Indexing API**: Gửi thông báo lập chỉ mục trực tiếp tới API của Google giúp trang của bạn được Googlebot thu thập dữ liệu trong vòng vài giờ thay vì hàng tuần.
* **Quản lý Hạn ngạch**: Gửi batch hoặc ping sitemap XML chuẩn hóa một cách tối ưu.

---

## 🔒 An Toàn Thông Tin (Security First)
Hệ thống được thiết kế bảo mật tuyệt đối cho thông tin của bạn:
* 🛡️ Toàn bộ khóa API (`GEMINI_API_KEY`, `DEVTO_API_KEY`) và file cấu hình tài khoản Google Service Account (`service_account.json`) được cấu hình thông qua file môi trường `.env`.
* 📁 File `.env` và thư mục dữ liệu cục bộ `.gitignore` được cấu hình nghiêm ngặt để **không bao giờ bị đẩy lên GitHub**, loại bỏ hoàn toàn nguy cơ rò rỉ thông tin cá nhân.

---

## 🛠️ Hướng Dẫn Cài Đặt Chi Tiết

### 1. Yêu cầu hệ thống
* **Python 3.10** hoặc **3.13** (Khuyên dùng Python 3.13 trên Windows để cài đặt gói thư viện biên dịch nhanh nhất).
* Trình duyệt Google Chrome hoặc Brave đã được cài đặt trên máy.

### 2. Các bước cài đặt

```powershell
# Bước 1: Tải kho mã nguồn về máy
git clone https://github.com/MinhHK68/GitSEO-GrowthSuite.git
cd GitSEO-GrowthSuite

# Bước 2: Khởi tạo môi trường ảo Python
py -3.13 -m venv .venv

# Kích hoạt môi trường ảo
# Trên Windows:
.\.venv\Scripts\activate
# Trên Linux/macOS:
source .venv/bin/activate

# Bước 3: Cài đặt các thư viện liên quan
pip install -r requirements.txt

# Bước 4: Tải driver trình duyệt Playwright
playwright install chromium
```

### 3. Cấu hình biến môi trường
Sao chép file mẫu `.env.example` thành `.env`:
```powershell
copy .env.example .env
```
Mở file `.env` vừa tạo và điền các khóa cấu hình của bạn:
```env
GEMINI_API_KEY=khóa_api_gemini_của_bạn
DEVTO_API_KEY=khóa_api_devto_của_bạn
GOOGLE_SERVICE_ACCOUNT_JSON=./config/service_account.json
DATABASE_URL=sqlite:///./data/gitseo.db
```

---

## 🚀 Hướng Dẫn Sử Dụng Step-by-Step

### 1. Khởi tạo Cơ sở dữ liệu
Trước khi chạy công cụ lần đầu tiên, hãy khởi tạo database SQLite để lưu lịch sử:
```powershell
python -m cli.main init
```

---

### 2. Tối ưu hóa On-page tài liệu (README)
Quét mật độ từ khóa và dùng AI viết lại README hấp dẫn:
```powershell
# Bước 1: Quét mật độ từ khóa hiện tại
python -m cli.main optimize scan --url "Đường_dẫn_đến_repo_của_bạn"

# Bước 2: Dùng AI viết lại file README.md tối ưu theo các từ khóa mục tiêu
python -m cli.main optimize enrich --file "./README.md" --keywords "seo tool, google indexing, automation"
```

---

### 3. Đăng bài PR nhận Backlink chất lượng
Đăng bài viết giới thiệu dự án lên mạng xã hội Dev.to:
```powershell
python -m cli.main syndicate publish --file "./data/your_article.md" --repo-url "https://lensghost-tool.web.app/" --author-url "https://github.com/MinhHK68" --platform devto --published
```

---

### 4. Gửi yêu cầu Google Index nhanh
Yêu cầu Googlebot vào đọc trang web của bạn ngay lập tức qua API:
```powershell
python -m cli.main index notify --url "https://yourwebsite.com"
```

---

### 5. Chạy chiến dịch giả lập tìm kiếm đẩy Top CTR
Thêm trình duyệt thực tế của bạn vào hệ thống và kích hoạt chiến dịch tìm kiếm:
```powershell
# Thêm profile Brave/Chrome đang dùng vào database
python -m cli.main workspace add-profile --name "MyBrave" --user-data-dir "C:\Users\Tên_User\AppData\Local\BraveSoftware\Brave-Browser\User Data" --profile-directory "Default"

# Chạy chiến dịch tự động tìm kiếm từ khóa và click trang của bạn
python -m cli.main workspace run --name "MyBrave" --keyword "xóa metadata ảnh ai" --target "yourwebsite.com" --hold 45
```

---

## 📄 Bản Quyền
Dự án được phân phối dưới giấy phép **MIT License**. Xem chi tiết tại tệp [LICENSE](LICENSE).

---

*Được phát triển và tối ưu bởi **[Huỳnh Kiến Minh (MinhHK68)](https://github.com/MinhHK68)***
