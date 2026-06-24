"""
cli/commands/syndication.py
----------------------------
CLI commands cho Module 2: Multi-Platform Syndication Engine.

Các lệnh:
    gitseo syndicate publish --file README.md --repo-url <url> --platform devto
    gitseo syndicate history
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

app = typer.Typer(help="📡 Multi-Platform Syndication Engine", no_args_is_help=True)
console = Console()


@app.command("publish")
def publish(
    file: Path = typer.Option(..., "--file", "-f", help="Đường dẫn file README.md đã tối ưu"),
    repo_url: str = typer.Option(..., "--repo-url", "-r", help="URL GitHub repo (dùng làm canonical URL)"),
    author_url: str = typer.Option(..., "--author-url", "-a", help="URL GitHub profile của tác giả"),
    platform: str = typer.Option("devto", "--platform", "-p", help="Nền tảng: devto | medium | all"),
    topics: str = typer.Option("", "--topics", "-t", help="Tags/topics, phân cách bằng dấu phẩy"),
    published: bool = typer.Option(False, "--published", help="Publish public (mặc định: draft)"),
):
    """
    Phân phối README thành bài viết blog lên các nền tảng.

    Ví dụ:

        gitseo syndicate publish --file README.md --repo-url https://github.com/u/r --author-url https://github.com/u --platform devto

        gitseo syndicate publish --file README.md --repo-url https://github.com/u/r --author-url https://github.com/u --platform all --published
    """
    if not file.exists():
        console.print(f"[red]❌ Không tìm thấy file: {file}[/red]")
        raise typer.Exit(1)

    from config.settings import get_settings
    from core.syndication.content_transformer import ContentTransformer
    from core.syndication.devto_client import DevToClient
    from core.syndication.medium_client import MediumClient

    settings = get_settings()
    readme_content = file.read_text(encoding="utf-8")
    topic_list = [t.strip() for t in topics.split(",") if t.strip()]
    transformer = ContentTransformer()
    publish_status = "public" if published else "draft"
    results = []

    platforms_to_run = ["devto", "medium"] if platform == "all" else [platform]

    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}[/cyan]"),
        transient=True,
    ) as progress:
        for plt in platforms_to_run:
            progress.add_task(f"Publish lên {plt}...", total=None)

            payload = transformer.transform(
                readme_content=readme_content,
                repo_url=repo_url,
                author_profile_url=author_url,
                topics=topic_list,
                platform=plt,
                publish_status=publish_status,
            )

            try:
                if plt == "devto":
                    if not settings.devto_api_key:
                        console.print("[red]❌ Thiếu DEVTO_API_KEY trong .env[/red]")
                        continue
                    client = DevToClient(api_key=settings.devto_api_key)
                    result = client.publish(payload, published=published)
                elif plt == "medium":
                    if not settings.medium_integration_token:
                        console.print("[red]❌ Thiếu MEDIUM_INTEGRATION_TOKEN trong .env[/red]")
                        continue
                    client = MediumClient(integration_token=settings.medium_integration_token)
                    result = client.publish(payload, publish_status=publish_status)
                else:
                    console.print(f"[red]❌ Nền tảng không hỗ trợ: {plt}[/red]")
                    continue

                results.append(result)
            except Exception as exc:
                console.print(f"[red]❌ Lỗi khi publish lên {plt}: {exc}[/red]")

    # In kết quả
    if results:
        console.print("\n[bold green]✅ Kết quả Syndication:[/bold green]")
        for r in results:
            icon = "🟢" if r["status"] in ("published", "public") else "🟡"
            console.print(f"  {icon} [{r['platform'].upper()}] {r['status'].upper()} → {r.get('url', 'N/A')}")


@app.command("history")
def history(
    limit: int = typer.Option(20, "--limit", "-n", help="Số bản ghi hiển thị"),
):
    """
    Xem lịch sử phân phối bài viết.
    """
    from db.database import get_db_manager
    from db.models import SyndicationArticle

    table = Table(title=f"Lịch sử Syndication (top {limit})", show_lines=True)
    table.add_column("ID", style="dim", width=5)
    table.add_column("Tiêu đề", style="cyan", min_width=30)
    table.add_column("Nền tảng", style="yellow", width=10)
    table.add_column("Trạng thái", width=12)
    table.add_column("URL", style="blue", min_width=30)
    table.add_column("Ngày tạo", width=20)

    db = get_db_manager()
    with db.get_session() as session:
        articles = (
            session.query(SyndicationArticle)
            .order_by(SyndicationArticle.created_at.desc())
            .limit(limit)
            .all()
        )

        for a in articles:
            status_color = "green" if a.status in ("published", "public") else "yellow"
            table.add_row(
                str(a.id),
                a.title[:50] if a.title else "—",
                a.platform.upper() if a.platform else "—",
                f"[{status_color}]{a.status}[/{status_color}]" if a.status else "—",
                a.article_url or "—",
                str(a.created_at)[:19] if a.created_at else "—",
            )

    console.print(table)
