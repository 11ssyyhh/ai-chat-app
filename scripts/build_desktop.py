"""Build a Windows desktop executable with PyInstaller."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    if importlib.util.find_spec("PyInstaller") is None:
        print("未安装 PyInstaller，请先执行：pip install -r requirements-desktop.txt")
        sys.exit(1)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        "ZhangWeiLegalAssistant",
        "--add-data",
        f"{ROOT / 'frontend'};frontend",
        "--add-data",
        f"{ROOT / 'data'};data",
        "--collect-data",
        "app",
        "--collect-all",
        "uvicorn",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
    ]
    if importlib.util.find_spec("webview") is not None:
        cmd += ["--hidden-import", "webview"]
    cmd.append(str(ROOT / "desktop_app.py"))

    subprocess.run(cmd, cwd=ROOT, check=True)
    print("Build complete: dist/ZhangWeiLegalAssistant/ZhangWeiLegalAssistant.exe")


if __name__ == "__main__":
    main()
