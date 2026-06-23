"""
cli/__main__.py
---------------
Cho phép chạy CLI bằng lệnh:
    python -m cli
    python -m cli.main
"""
from cli.main import app

if __name__ == "__main__":
    app()
