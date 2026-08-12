"""Headless browser smoke test for M3 services, process and documents UI."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
PORT = 8010
BASE_URL = f"http://127.0.0.1:{PORT}"


def main() -> int:
    tmp_dir = Path(tempfile.mkdtemp(prefix="m3-smoke-"))
    env = os.environ.copy()
    env.update(
        {
            "MY_LEGAL_DB": str(tmp_dir / "smoke.db"),
            "MY_LEGAL_DATABASE_URL": "",
            "MY_LEGAL_OTP_DEBUG": "true",
            "MY_LEGAL_OTP_COOLDOWN_SECONDS": "0",
            "MY_LEGAL_JWT_SECRET": "smoke-secret-0123456789abcdef0123456789abcdef",
        }
    )
    stdout = open(tmp_dir / "server.log", "w", encoding="utf-8")
    stderr = open(tmp_dir / "server.err.log", "w", encoding="utf-8")
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
        ],
        cwd=str(REPO),
        env=env,
        stdout=stdout,
        stderr=stderr,
    )
    try:
        time.sleep(2)
        import httpx

        for _ in range(30):
            try:
                if httpx.get(f"{BASE_URL}/api/health", timeout=2).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.5)

        phone = "13800138999"
        with httpx.Client(base_url=BASE_URL, timeout=15) as client:
            code = client.post(
                "/api/auth/code", json={"phone": phone}
            ).json()["debug_code"]
            auth = client.post(
                "/api/auth/verify", json={"phone": phone, "code": code}
            ).json()
        token = auth["token"]

        from playwright.sync_api import sync_playwright

        console_errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.add_init_script(
                f"localStorage.setItem('myLegalToken', '{token}');"
            )
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            page.on("pageerror", lambda exc: console_errors.append(str(exc)))
            page.goto(BASE_URL, wait_until="networkidle")
            page.wait_for_selector("#authOverlay", state="hidden", timeout=10000)

            page.wait_for_selector(".compliance-bar", timeout=10000)
            assert "不构成正式法律意见" in page.text_content(".compliance-bar")
            page.click("#complianceInfoBtn")
            page.wait_for_selector("#complianceModal", state="visible", timeout=10000)
            assert "服务须知" in page.text_content("#complianceModal")
            page.click("#complianceModalClose")
            page.wait_for_selector("#complianceModal", state="hidden", timeout=10000)

            page.click('button[data-tab="services"]')
            page.wait_for_selector("#skillList .skill-card", timeout=10000)
            assert page.locator("#skillList .skill-card").count() == 5
            page.screenshot(path=str(REPO / "data" / "m3-services-smoke.png"))

            page.click('button[data-tab="cases"]')
            page.click("#newCaseBtn")
            page.fill('#caseForm input[name="title"]', "冒烟案件")
            page.select_option('#caseForm select[name="skill_id"]', "labor")
            page.click('[data-case-action="save"]')
            page.wait_for_selector("#processPanel .process-node", timeout=10000)
            page.wait_for_selector("#documentsPanel .doc-form", timeout=10000)
            assert page.locator("#processPanel .process-node").count() == 5
            page.screenshot(path=str(REPO / "data" / "m3-case-smoke.png"))

            page.click('button[data-tab="chat"]')
            page.fill("#messageInput", "公司拖欠工资怎么办？")
            page.click("#sendBtn")
            page.wait_for_selector(".message.assistant .legal-note", timeout=15000)
            assert page.locator(".message.assistant .legal-note").count() >= 1
            browser.close()

        print("OK skills=5 process_nodes=5 compliance_note=1")
        print("console_errors=", console_errors)
        return 0
    finally:
        server.terminate()
        server.wait(timeout=10)
        stdout.close()
        stderr.close()
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
