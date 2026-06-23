"""
cli/main.py
-----------
Entry point chính của GitSEO-GrowthSuite CLI.
Tất cả các sub-commands được đăng ký tại đây.

Cách chạy:
    python -m cli.main --help
    gitseo --help          # Nếu đã cài đặt qua pip
"""

import typer
from rich.console import Console
from rich.panel import Panel
from rich import print as rprint

from cli.commands.optimizer import app as optimizer_app
from cli.commands.syndication import app as syndication_app
from cli.commands.workspace import app as workspace_app
from cli.commands.indexing import app as indexing_app

# Khởi tạo Typer app chính
app = typer.Typer(
    name="gitseo",
    help="🚀 GitSEO-GrowthSuite — Digital Entity Optimization & Productivity Suite",
    rich_markup_mode="rich",
    no_args_is_help=True,
    add_completion=False,
)

console = Console()

# Đăng ký các sub-command groups
app.add_typer(optimizer_app,    name="optimize",    help="🧠 Module 1: AI-Powered README Optimizer")
app.add_typer(syndication_app,  name="syndicate",   help="📡 Module 2: Multi-Platform Syndication Engine")
app.add_typer(workspace_app,    name="workspace",   help="🖥️  Module 3: Chrome Multi-Profile Orchestrator")
app.add_typer(indexing_app,     name="index",       help="🔍 Module 4: Google Indexing Activator")


@app.command("init")
def init_db():
    """
    Khởi tạo database và cấu trúc thư mục cần thiết.
    Chạy lệnh này một lần sau khi cài đặt.
    """
    from db.database import get_db_manager
    from pathlib import Path

    console.print(Panel(
        "[bold cyan]Khởi tạo GitSEO-GrowthSuite...[/bold cyan]",
        border_style="cyan",
    ))

    # Tạo các thư mục cần thiết
    dirs = ["data", "logs", "config", "data/profiles"]
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
        console.print(f"  [green]✓[/green] Thư mục: {d}/")

    # Khởi tạo database
    db = get_db_manager()
    db.init_db()
    console.print(f"  [green]✓[/green] Database: data/gitseo.db")

    # Kiểm tra file .env
    if not Path(".env").exists():
        import shutil
        if Path(".env.example").exists():
            shutil.copy(".env.example", ".env")
            console.print("  [yellow]⚠️[/yellow]  File .env đã được tạo từ .env.example")
            console.print("  [yellow]   Hãy điền API keys vào file .env trước khi sử dụng![/yellow]")
    else:
        console.print("  [green]✓[/green] File .env đã tồn tại")

    console.print("\n[bold green]✅ Khởi tạo hoàn tất! Chạy 'gitseo --help' để bắt đầu.[/bold green]")


@app.command("version")
def show_version():
    """Hiển thị phiên bản hiện tại."""
    rprint("[bold cyan]GitSEO-GrowthSuite[/bold cyan] v[bold]0.1.0[/bold]")


if __name__ == "__main__":
    app()
