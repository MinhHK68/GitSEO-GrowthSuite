"""
cli/commands/indexing.py
-------------------------
CLI commands cho Module 4: Google Indexing Activator.

Các lệnh:
    gitseo index notify  --url <url> [--type URL_UPDATED]
    gitseo index batch   --file urls.txt
    gitseo index ping    --sitemap <sitemap_url>
    gitseo index history
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="🔍 Google Indexing Activator", no_args_is_help=True)
console = Console()


@app.command("notify")
def notify_url(
    url: str = typer.Option(..., "--url", "-u", help="URL cần yêu cầu Google index"),
    notification_type: str = typer.Option(
        "URL_UPDATED", "--type", "-t",
        help="Loại thông báo: URL_UPDATED | URL_DELETED"
    ),
):
    """
    Gửi yêu cầu index một URL tới Google Indexing API.

    Ví dụ:

        gitseo index notify --url https://mysite.com/page

        gitseo index notify --url https://mysite.com/old-page --type URL_DELETED
    """
    from config.settings import get_settings
    from core.indexing.indexing_api import GoogleIndexingAPI

    settings = get_settings()

    try:
        api = GoogleIndexingAPI(service_account_path=settings.google_service_account_json)
        result = api.notify_url(url, notification_type)

        if result["status"] == "success":
            console.print(f"[green]✅ Google đã nhận yêu cầu index: {url}[/green]")
        else:
            console.print(f"[red]❌ Lỗi HTTP {result['http_code']}: {result.get('message', '')}[/red]")
    except FileNotFoundError as exc:
        console.print(f"[red]❌ {exc}[/red]")
        raise typer.Exit(1)


@app.command("batch")
def batch_notify(
    file: Path = typer.Option(..., "--file", "-f", help="File text chứa danh sách URL (mỗi dòng 1 URL)"),
    notification_type: str = typer.Option("URL_UPDATED", "--type", "-t"),
):
    """
    Gửi yêu cầu index hàng loạt từ file text.

    Ví dụ:

        gitseo index batch --file urls.txt
    """
    if not file.exists():
        console.print(f"[red]❌ Không tìm thấy file: {file}[/red]")
        raise typer.Exit(1)

    urls = [
        line.strip() for line in file.read_text(encoding="utf-8").splitlines()
        if line.strip() and line.strip().startswith("http")
    ]

    if not urls:
        console.print("[yellow]Không tìm thấy URL hợp lệ trong file.[/yellow]")
        return

    console.print(f"[cyan]▶ Gửi yêu cầu index cho {len(urls)} URLs...[/cyan]")

    from config.settings import get_settings
    from core.indexing.indexing_api import GoogleIndexingAPI

    settings = get_settings()
    api = GoogleIndexingAPI(service_account_path=settings.google_service_account_json)
    results = api.notify_batch(urls, notification_type)

    success = sum(1 for r in results if r.get("status") == "success")
    skipped = sum(1 for r in results if r.get("status") == "skipped")
    failed = len(results) - success - skipped

    console.print(f"\n[bold]Kết quả: ✅ {success} thành công | ⚠️  {skipped} bỏ qua | ❌ {failed} lỗi[/bold]")


@app.command("ping")
def ping_sitemap(
    sitemap: str = typer.Option(..., "--sitemap", "-s", help="URL file sitemap.xml"),
):
    """
    Ping sitemap.xml tới Google để kích hoạt crawl.

    Ví dụ:

        gitseo index ping --sitemap https://mysite.com/sitemap.xml
    """
    from core.indexing.sitemap_ping import SitemapPinger

    pinger = SitemapPinger()
    result = pinger.ping(sitemap)

    if result["status"] == "success":
        console.print(f"[green]✅ Google đã nhận ping sitemap: {sitemap}[/green]")
    else:
        console.print(f"[yellow]⚠️  Ping trả về HTTP {result['http_code']}: {sitemap}[/yellow]")


@app.command("history")
def indexing_history(
    limit: int = typer.Option(20, "--limit", "-n", help="Số bản ghi hiển thị"),
):
    """
    Xem lịch sử gửi yêu cầu Google Indexing.
    """
    from db.database import get_db_manager
    from db.models import IndexingRecord

    db = get_db_manager()
    with db.get_session() as session:
        records = (
            session.query(IndexingRecord)
            .order_by(IndexingRecord.submitted_at.desc())
            .limit(limit)
            .all()
        )

    table = Table(title=f"Lịch sử Google Indexing (top {limit})", show_lines=True)
    table.add_column("ID", style="dim", width=5)
    table.add_column("URL", style="cyan", min_width=40)
    table.add_column("Loại", width=14)
    table.add_column("HTTP", justify="center", width=6)
    table.add_column("Thời gian", width=20)

    for r in records:
        http_color = "green" if r.response_status == 200 else "red"
        table.add_row(
            str(r.id),
            r.url[:60],
            r.notification_type,
            f"[{http_color}]{r.response_status}[/{http_color}]",
            str(r.submitted_at)[:19] if r.submitted_at else "—",
        )

    console.print(table)
