"""
cli/commands/optimizer.py
--------------------------
CLI commands cho Module 1: AI-Powered On-Page Optimizer.

Các lệnh:
    gitseo optimize scan   --url <github_url> --keywords <kw1,kw2>
    gitseo optimize scan   --file README.md   --keywords <kw1,kw2>
    gitseo optimize enrich --url <github_url> --keywords <kw1,kw2> [--output ./out]
    gitseo optimize enrich --file README.md   --keywords <kw1,kw2> [--save]
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(help="🧠 AI-Powered README Optimizer", no_args_is_help=True)
console = Console()


@app.command("scan")
def scan(
    url: Optional[str] = typer.Option(None, "--url", "-u", help="URL GitHub repo công khai"),
    file: Optional[Path] = typer.Option(None, "--file", "-f", help="Đường dẫn file README.md cục bộ"),
    keywords: str = typer.Option(..., "--keywords", "-k", help="Từ khóa mục tiêu, phân cách bằng dấu phẩy"),
):
    """
    Phân tích cấu trúc và mật độ từ khóa của README.

    Ví dụ:

        gitseo optimize scan --url https://github.com/user/repo --keywords "python,automation"

        gitseo optimize scan --file ./README.md --keywords "seo,github,tool"
    """
    if not url and not file:
        console.print("[red]❌ Phải cung cấp --url hoặc --file[/red]")
        raise typer.Exit(1)

    keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]

    from core.optimizer.scanner import ContentScanner

    scanner = ContentScanner()

    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}[/cyan]"),
        transient=True,
    ) as progress:
        progress.add_task("Đang phân tích README...", total=None)

        if url:
            report = scanner.scan_from_github_url(url, keyword_list)
        else:
            report = scanner.scan_from_file(file, keyword_list)

    # In báo cáo
    print(report.summary())


@app.command("enrich")
def enrich(
    url: Optional[str] = typer.Option(None, "--url", "-u", help="URL GitHub repo công khai"),
    file: Optional[Path] = typer.Option(None, "--file", "-f", help="Đường dẫn file README.md cục bộ"),
    keywords: str = typer.Option(..., "--keywords", "-k", help="Từ khóa mục tiêu, phân cách bằng dấu phẩy"),
    output_dir: Path = typer.Option(Path("."), "--output", "-o", help="Thư mục xuất file README đã tối ưu"),
    preview: bool = typer.Option(False, "--preview", "-p", help="Xem trước nội dung (không ghi file)"),
    no_backup: bool = typer.Option(False, "--no-backup", help="Không tạo file backup"),
):
    """
    Tối ưu hóa README bằng AI và xuất file mới.

    Ví dụ:

        gitseo optimize enrich --url https://github.com/user/repo --keywords "python,seo"

        gitseo optimize enrich --file README.md --keywords "automation" --preview
    """
    if not url and not file:
        console.print("[red]❌ Phải cung cấp --url hoặc --file[/red]")
        raise typer.Exit(1)

    keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]

    from core.optimizer.scanner import ContentScanner
    from core.optimizer.ai_enricher import AIEnricher
    from core.optimizer.readme_builder import ReadmeBuilder

    scanner = ContentScanner()
    enricher = AIEnricher.from_settings()
    builder = ReadmeBuilder(output_dir=output_dir)

    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}[/cyan]"),
        transient=True,
    ) as progress:
        task = progress.add_task("Bước 1/3: Đang quét README...", total=None)

        if url:
            report = scanner.scan_from_github_url(url, keyword_list)
        else:
            report = scanner.scan_from_file(file, keyword_list)

        progress.update(task, description="Bước 2/3: AI đang tối ưu hóa nội dung...")
        result = enricher.enrich_readme(report.raw_content, keyword_list)

        progress.update(task, description="Bước 3/3: Đang xuất file...")

    if preview:
        console.print("\n[bold cyan]--- PREVIEW (50 dòng đầu) ---[/bold cyan]")
        console.print(builder.preview(result))
    else:
        saved_path = builder.save(
            enrichment=result,
            original_report=report,
            create_backup=not no_backup,
        )
        console.print(f"\n[bold green]✅ Đã lưu: {saved_path}[/bold green]")
        console.print(f"[dim]Topics gợi ý: {', '.join(result.suggested_topics[:10])}[/dim]")
