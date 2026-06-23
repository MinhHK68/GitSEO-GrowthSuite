"""
cli/commands/workspace.py
--------------------------
CLI commands cho Module 3: Chrome Multi-Profile Workspace Orchestrator.

Các lệnh:
    gitseo workspace add     --name <name> --path <path> [--proxy ip:port]
    gitseo workspace list
    gitseo workspace remove  --name <name>
    gitseo workspace run     --name <name> --keyword <kw> [--target <url_part>]
    gitseo workspace run-all --keyword <kw> [--target <url_part>]
"""

import asyncio
from typing import Optional

import typer
from rich.console import Console

app = typer.Typer(help="🖥️  Chrome Multi-Profile Workspace Orchestrator", no_args_is_help=True)
console = Console()


@app.command("add")
def add_profile(
    name: str = typer.Option(..., "--name", "-n", help="Tên định danh profile (duy nhất)"),
    path: str = typer.Option(..., "--path", "-p", help="Đường dẫn thư mục Chrome User Data"),
    proxy: Optional[str] = typer.Option(None, "--proxy", help="Proxy IP:PORT (ví dụ: 192.168.1.1:8080)"),
    proxy_user: Optional[str] = typer.Option(None, "--proxy-user", help="Username xác thực proxy"),
    proxy_pass: Optional[str] = typer.Option(None, "--proxy-pass", help="Password xác thực proxy"),
    notes: Optional[str] = typer.Option(None, "--notes", help="Ghi chú tùy chọn"),
):
    """
    Đăng ký một Chrome Profile mới vào hệ thống.

    Ví dụ:

        gitseo workspace add --name "VN-01" --path "/home/user/.config/chrome/Profile 1"

        gitseo workspace add --name "VN-02" --path "C:/Users/user/AppData/Chrome/Profile 2" --proxy 1.2.3.4:8080
    """
    from core.workspace.profile_manager import ProfileManager

    proxy_config = None
    if proxy:
        proxy_config = {"server": proxy}
        if proxy_user:
            proxy_config["username"] = proxy_user
        if proxy_pass:
            proxy_config["password"] = proxy_pass

    try:
        pm = ProfileManager()
        profile = pm.add_profile(
            name=name,
            profile_path=path,
            proxy_config=proxy_config,
            notes=notes,
        )
        console.print(f"[bold green]✅ Đã thêm profile '[cyan]{profile.name}[/cyan]' (ID={profile.id})[/bold green]")
        if proxy_config:
            console.print(f"   Proxy: [yellow]{proxy_config['server']}[/yellow]")
    except ValueError as exc:
        console.print(f"[red]❌ {exc}[/red]")
        raise typer.Exit(1)


@app.command("list")
def list_profiles(
    all_profiles: bool = typer.Option(False, "--all", "-a", help="Hiển thị cả profile inactive"),
):
    """
    Liệt kê tất cả Chrome Profiles đã đăng ký.
    """
    from core.workspace.profile_manager import ProfileManager

    pm = ProfileManager()
    profiles = pm.list_profiles(active_only=not all_profiles)

    if not profiles:
        console.print("[yellow]Chưa có profile nào. Dùng 'gitseo workspace add' để thêm.[/yellow]")
        return

    pm.print_table(profiles)
    console.print(f"[dim]Tổng: {len(profiles)} profile(s)[/dim]")


@app.command("remove")
def remove_profile(
    name: str = typer.Option(..., "--name", "-n", help="Tên profile cần xóa"),
    force: bool = typer.Option(False, "--force", "-f", help="Xóa không cần xác nhận"),
):
    """
    Xóa một Chrome Profile khỏi hệ thống.
    """
    from core.workspace.profile_manager import ProfileManager

    if not force:
        confirm = typer.confirm(f"Xác nhận xóa profile '{name}'?")
        if not confirm:
            console.print("[yellow]Hủy bỏ.[/yellow]")
            return

    try:
        pm = ProfileManager()
        pm.delete_profile(name)
        console.print(f"[green]✅ Đã xóa profile '[cyan]{name}[/cyan]'[/green]")
    except ValueError as exc:
        console.print(f"[red]❌ {exc}[/red]")
        raise typer.Exit(1)


@app.command("set-proxy")
def set_proxy(
    name: str = typer.Option(..., "--name", "-n", help="Tên profile"),
    proxy: Optional[str] = typer.Option(None, "--proxy", help="IP:PORT (bỏ trống để xóa proxy)"),
    proxy_user: Optional[str] = typer.Option(None, "--proxy-user"),
    proxy_pass: Optional[str] = typer.Option(None, "--proxy-pass"),
):
    """
    Cập nhật hoặc xóa proxy cho một profile.
    """
    from core.workspace.profile_manager import ProfileManager

    proxy_config = None
    if proxy:
        proxy_config = {"server": proxy}
        if proxy_user:
            proxy_config["username"] = proxy_user
        if proxy_pass:
            proxy_config["password"] = proxy_pass

    try:
        pm = ProfileManager()
        pm.update_proxy(name, proxy_config)
        if proxy_config:
            console.print(f"[green]✅ Đã cập nhật proxy cho '{name}': {proxy}[/green]")
        else:
            console.print(f"[green]✅ Đã xóa proxy cho '{name}'[/green]")
    except ValueError as exc:
        console.print(f"[red]❌ {exc}[/red]")
        raise typer.Exit(1)


@app.command("run")
def run_workflow(
    name: str = typer.Option(..., "--name", "-n", help="Tên profile cần chạy"),
    keyword: str = typer.Option(..., "--keyword", "-k", help="Từ khóa tìm kiếm trên Google"),
    target: Optional[str] = typer.Option(None, "--target", "-t", help="Chuỗi nhận diện URL mục tiêu"),
    hold: int = typer.Option(30, "--hold", help="Số giây giữ trang mở (mặc định: 30)"),
):
    """
    Chạy workflow tự động hóa cho một profile.

    Ví dụ:

        gitseo workspace run --name "VN-01" --keyword "python seo tool" --target "github.com/myuser"

        gitseo workspace run --name "VN-01" --keyword "automation playwright" --hold 60
    """
    from core.workspace.workflow_runner import WorkflowRunner

    console.print(f"[cyan]▶ Chạy workflow: profile=[bold]{name}[/bold] | keyword=[bold]{keyword}[/bold][/cyan]")
    if target:
        console.print(f"[dim]  Target URL chứa: '{target}'[/dim]")

    runner = WorkflowRunner()

    run_result = asyncio.run(
        runner.run_single(
            profile_name=name,
            keyword=keyword,
            target_url_contains=target,
            hold_seconds=hold,
        )
    )

    status_color = "green" if run_result.status == "success" else "red"
    icon = "✅" if run_result.status == "success" else "❌"
    console.print(f"[{status_color}]{icon} Trạng thái: {run_result.status.upper()}[/{status_color}]")
    if run_result.target_url:
        console.print(f"[dim]  URL đã điều hướng: {run_result.target_url}[/dim]")
    if run_result.error_message:
        console.print(f"[red]  Lỗi: {run_result.error_message}[/red]")


@app.command("run-all")
def run_all_profiles(
    keyword: str = typer.Option(..., "--keyword", "-k", help="Từ khóa tìm kiếm"),
    target: Optional[str] = typer.Option(None, "--target", "-t", help="Chuỗi nhận diện URL mục tiêu"),
    hold: int = typer.Option(30, "--hold", help="Số giây giữ trang mở"),
):
    """
    Chạy workflow tuần tự trên TẤT CẢ profiles đang active.

    Ví dụ:

        gitseo workspace run-all --keyword "python automation" --target "github.com/myuser" --hold 45
    """
    from core.workspace.profile_manager import ProfileManager
    from core.workspace.workflow_runner import WorkflowRunner

    pm = ProfileManager()
    profiles = pm.list_profiles(active_only=True)

    if not profiles:
        console.print("[yellow]Không có profile active nào.[/yellow]")
        return

    console.print(f"[cyan]▶ Chạy workflow trên [bold]{len(profiles)}[/bold] profiles...[/cyan]")
    console.print(f"[dim]  Keyword: '{keyword}' | Hold: {hold}s[/dim]\n")

    runner = WorkflowRunner()
    profile_names = [p.name for p in profiles]

    results = asyncio.run(
        runner.run_batch(
            profile_names=profile_names,
            keyword=keyword,
            target_url_contains=target,
            hold_seconds=hold,
        )
    )

    # Tổng kết
    success = sum(1 for r in results if r.status == "success")
    console.print(f"\n[bold]Tổng kết: {success}/{len(results)} thành công[/bold]")
