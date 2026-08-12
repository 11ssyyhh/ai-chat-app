"""Desktop launcher for the legal workbench.

Starts the FastAPI server on localhost and opens the app in a native webview
window when pywebview is installed; otherwise it opens the default browser.
Run `python desktop_app.py --headless` to start only the server (for tests).
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path


DEFAULT_PORT = 8123


def _configure_stdio() -> None:
    """Keep windowed/frozen builds from crashing on console output."""
    if not getattr(sys, "frozen", False):
        return
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is None:
            setattr(sys, stream_name, open(os.devnull, "w", encoding="utf-8"))
        elif hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:  # noqa: BLE001 - best effort
                pass


def resolve_data_dir() -> Path:
    env_dir = os.environ.get("MY_LEGAL_DATA_DIR")
    if env_dir:
        return Path(env_dir).resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data"
    return Path(__file__).resolve().parent / "data"


def prepare_environment(port: int) -> Path:
    data_dir = resolve_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    upload_dir = data_dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MY_LEGAL_DB", str(data_dir / "my_legal_assistant.db"))
    os.environ.setdefault("MY_LEGAL_UPLOAD_DIR", str(upload_dir))
    return data_dir


def wait_until_ready(port: int, timeout: float = 30.0) -> bool:
    url = f"http://127.0.0.1:{port}/api/health"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return True
        except Exception:  # noqa: BLE001 - server is still booting
            time.sleep(0.2)
    return False


def start_server(port: int):
    import uvicorn
    from app.main import app

    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    return server


def open_window(port: int) -> None:
    url = f"http://127.0.0.1:{port}/"
    try:
        import webview

        webview.create_window(
            "张伟律师法律工作台",
            url,
            width=1280,
            height=860,
            min_size=(960, 640),
        )
        webview.start()
    except Exception:  # noqa: BLE001 - fall back to the default browser
        webbrowser.open(url)
        print(f"已在默认浏览器打开：{url}")
        threading.Event().wait()


def main() -> None:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="张伟律师法律工作台桌面版")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--headless", action="store_true", help="只启动服务，不打开窗口")
    args = parser.parse_args()

    data_dir = prepare_environment(args.port)
    start_server(args.port)
    if not wait_until_ready(args.port):
        print("本地服务启动失败，请查看日志。", file=sys.stderr)
        sys.exit(1)

    print(f"张伟律师法律工作台已启动：http://127.0.0.1:{args.port}/")
    print(f"数据目录：{data_dir}")
    if args.headless:
        threading.Event().wait()
    else:
        open_window(args.port)


if __name__ == "__main__":
    main()
