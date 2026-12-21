"""Capture genuine 1440x900 PNG screenshots from the live running Streamlit app.

Uses locally installed Google Chrome via DevTools Protocol (CDP) + `websockets`
(already included in requirements via Streamlit). No external APIs or mockups.
"""

from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import tempfile
import time
from pathlib import Path

import requests
import websockets

ROOT_DIR = Path(__file__).resolve().parent.parent
SHOTS_DIR = ROOT_DIR / "docs" / "screenshots"
_CANDIDATE_BROWSERS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
CHROME_PATH = next((p for p in _CANDIDATE_BROWSERS if p.exists()), _CANDIDATE_BROWSERS[0])
APP_URL = "http://localhost:8501"
DEBUG_PORT = 9229


async def cdp_send(ws, method: str, params: dict | None = None, msg_id: int = 1) -> dict:
    payload = {"id": msg_id, "method": method}
    if params:
        payload["params"] = params
    await ws.send(json.dumps(payload))
    while True:
        raw = await ws.recv()
        data = json.loads(raw)
        if data.get("id") == msg_id:
            return data


async def js_eval(ws, expr: str, msg_id: int) -> object:
    resp = await cdp_send(
        ws,
        "Runtime.evaluate",
        {"expression": expr, "returnByValue": True, "awaitPromise": True},
        msg_id=msg_id,
    )
    return resp.get("result", {}).get("result", {}).get("value")


async def save_shot(ws, path: Path, msg_id: int) -> None:
    resp = await cdp_send(ws, "Page.captureScreenshot", {"format": "png"}, msg_id=msg_id)
    b64 = resp["result"]["data"]
    path.write_bytes(base64.b64decode(b64))
    print(f"Saved {path.name} ({path.stat().st_size:,} bytes)")


async def wait_streamlit_idle(ws, mid: int, min_wait: float = 2.0, timeout: float = 25.0) -> int:
    await asyncio.sleep(min_wait)
    deadline = time.time() + timeout
    while time.time() < deadline:
        mid += 1
        busy = await js_eval(
            ws,
            """(() => {
                const status = document.querySelector('[data-testid="stStatusWidget"]');
                const skeleton = document.querySelector('[data-testid="stSkeleton"]');
                return Boolean((status && status.innerText.includes('Running')) || skeleton);
            })()""",
            mid,
        )
        if not busy:
            await asyncio.sleep(1.0)
            return mid
        await asyncio.sleep(0.5)
    return mid


async def click_by_text(ws, text: str, selector: str, mid: int) -> tuple[bool, int]:
    mid += 1
    clicked = await js_eval(
        ws,
        f"""(() => {{
            const els = Array.from(document.querySelectorAll({json.dumps(selector)}));
            const target = els.find(el => el.innerText && el.innerText.trim().includes({json.dumps(text)}));
            if (target) {{ target.click(); return true; }}
            return false;
        }})()""",
        mid,
    )
    return bool(clicked), mid


async def capture_all() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    user_data = tempfile.mkdtemp(prefix="bookwise_cdp_")
    proc = subprocess.Popen(
        [
            str(CHROME_PATH),
            "--headless=new",
            f"--remote-debugging-port={DEBUG_PORT}",
            f"--user-data-dir={user_data}",
            "--window-size=1440,900",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            APP_URL,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait for DevTools target
        ws_url = None
        for _ in range(30):
            try:
                tabs = requests.get(f"http://127.0.0.1:{DEBUG_PORT}/json/list", timeout=2).json()
                page_tab = next((t for t in tabs if t.get("type") == "page"), None)
                if page_tab:
                    ws_url = page_tab["webSocketDebuggerUrl"]
                    break
            except Exception:
                await asyncio.sleep(0.5)
        if not ws_url:
            raise RuntimeError("Could not connect to headless Chrome CDP endpoint.")

        async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
            mid = 1
            await cdp_send(ws, "Page.enable", msg_id=mid)
            mid += 1
            await cdp_send(
                ws,
                "Emulation.setDeviceMetricsOverride",
                {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
                msg_id=mid,
            )
            mid += 1

            # Wait for Welcome screen button to appear
            for _ in range(40):
                mid += 1
                ready = await js_eval(ws, "document.body.innerText.includes('Enter as Demo Librarian')", mid)
                if ready:
                    break
                await asyncio.sleep(0.5)
            mid = await wait_streamlit_idle(ws, mid, min_wait=1.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "01_welcome.png", mid)

            # Click Enter as Demo Librarian -> Dashboard
            ok, mid = await click_by_text(ws, "Enter as Demo Librarian", "button", mid)
            assert ok, "Could not click Demo Librarian button"
            for _ in range(40):
                mid += 1
                ready = await js_eval(ws, "document.body.innerText.includes('Library Operations Dashboard')", mid)
                if ready:
                    break
                await asyncio.sleep(0.5)
            mid = await wait_streamlit_idle(ws, mid, min_wait=3.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "02_dashboard.png", mid)

            # Navigate to Book Catalog
            ok, mid = await click_by_text(ws, "Book Catalog", '[data-testid="stSidebar"] label', mid)
            assert ok, "Could not navigate to Book Catalog"
            mid = await wait_streamlit_idle(ws, mid, min_wait=2.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "03_catalog.png", mid)

            # Navigate to AI Recommendations (Similar Books)
            ok, mid = await click_by_text(ws, "AI Recommendations", '[data-testid="stSidebar"] label', mid)
            assert ok, "Could not navigate to AI Recommendations"
            mid = await wait_streamlit_idle(ws, mid, min_wait=3.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "04_ai_recommendations.png", mid)

            # Switch to Methodology & Evaluation tab
            ok, mid = await click_by_text(ws, "Methodology & Evaluation", '[role="tab"]', mid)
            if not ok:
                ok, mid = await click_by_text(ws, "Methodology", 'button', mid)
            if ok:
                mid = await wait_streamlit_idle(ws, mid, min_wait=3.5)
                mid += 1
                await save_shot(ws, SHOTS_DIR / "05_ai_evaluation.png", mid)
            else:
                print("WARN: Could not click Methodology & Evaluation tab")

            # Navigate to Admin & Audit and click Run Integrity Check
            ok, mid = await click_by_text(ws, "Admin & Audit", '[data-testid="stSidebar"] label', mid)
            assert ok, "Could not navigate to Admin & Audit"
            mid = await wait_streamlit_idle(ws, mid, min_wait=2.0)
            await click_by_text(ws, "Run Integrity Check", "button", mid)
            mid = await wait_streamlit_idle(ws, mid, min_wait=2.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "06_circulation_admin.png", mid)

            # Check horizontal overflow at 4 viewports on Dashboard
            await click_by_text(ws, "Dashboard", '[data-testid="stSidebar"] label', mid)
            mid = await wait_streamlit_idle(ws, mid, min_wait=2.0)
            for w, h in [(1440, 900), (1280, 800), (768, 1024), (390, 844)]:
                mid += 1
                await cdp_send(ws, "Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": w < 600}, msg_id=mid)
                await asyncio.sleep(0.8)
                mid += 1
                dims = await js_eval(ws, "({sw: document.documentElement.scrollWidth, iw: window.innerWidth})", mid)
                print(f"Viewport {w}x{h}: scrollWidth={dims['sw']} innerWidth={dims['iw']} overflow={dims['sw'] > dims['iw'] + 2}")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(capture_all())
