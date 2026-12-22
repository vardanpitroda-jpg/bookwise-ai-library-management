"""Capture additional genuine screenshots (Issue & Return + Reports charts)."""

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
DEBUG_PORT = 9231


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
        ws, "Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True}, msg_id=msg_id
    )
    return resp.get("result", {}).get("result", {}).get("value")


async def save_shot(ws, path: Path, msg_id: int) -> None:
    resp = await cdp_send(ws, "Page.captureScreenshot", {"format": "png"}, msg_id=msg_id)
    path.write_bytes(base64.b64decode(resp["result"]["data"]))
    print(f"Saved {path.name} ({path.stat().st_size:,} bytes)")


async def wait_idle(ws, mid: int, min_wait: float = 2.5) -> int:
    await asyncio.sleep(min_wait)
    deadline = time.time() + 25.0
    while time.time() < deadline:
        mid += 1
        busy = await js_eval(
            ws,
            """(() => {
                const s = document.querySelector('[data-testid="stStatusWidget"]');
                const k = document.querySelector('[data-testid="stSkeleton"]');
                return Boolean((s && s.innerText.includes('Running')) || k);
            })()""",
            mid,
        )
        if not busy:
            await asyncio.sleep(0.8)
            return mid
        await asyncio.sleep(0.4)
    return mid


async def click_text(ws, text: str, selector: str, mid: int) -> tuple[bool, int]:
    mid += 1
    ok = await js_eval(
        ws,
        f"""(() => {{
            const els = Array.from(document.querySelectorAll({json.dumps(selector)}));
            const t = els.find(e => e.innerText && e.innerText.trim().includes({json.dumps(text)}));
            if (t) {{ t.click(); return true; }}
            return false;
        }})()""",
        mid,
    )
    return bool(ok), mid


async def main() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    user_data = tempfile.mkdtemp(prefix="bookwise_extra_cdp_")
    proc = subprocess.Popen(
        [
            str(CHROME_PATH), "--headless=new", f"--remote-debugging-port={DEBUG_PORT}",
            f"--user-data-dir={user_data}", "--window-size=1440,900",
            "--disable-gpu", "--no-first-run", "--no-default-browser-check", APP_URL,
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = None
        for _ in range(30):
            try:
                tabs = requests.get(f"http://127.0.0.1:{DEBUG_PORT}/json/list", timeout=2).json()
                tab = next((t for t in tabs if t.get("type") == "page"), None)
                if tab:
                    ws_url = tab["webSocketDebuggerUrl"]
                    break
            except Exception:
                await asyncio.sleep(0.5)
        if not ws_url:
            raise RuntimeError("Could not connect to Chrome CDP")

        async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
            mid = 1
            await cdp_send(ws, "Page.enable", msg_id=mid)
            mid += 1
            await cdp_send(
                ws, "Emulation.setDeviceMetricsOverride",
                {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False}, msg_id=mid,
            )
            mid += 1
            for _ in range(80):
                mid += 1
                if await js_eval(ws, "document.body.innerText.includes('Enter as Demo Librarian')", mid):
                    break
                await asyncio.sleep(0.5)
            mid = await wait_idle(ws, mid, 1.5)
            ok, mid = await click_text(ws, "Enter as Demo Librarian", "button", mid)
            assert ok, "Enter as Demo Librarian button not found"
            for _ in range(40):
                mid += 1
                if await js_eval(ws, "document.body.innerText.includes('Library Operations Dashboard')", mid):
                    break
                await asyncio.sleep(0.5)
            mid = await wait_idle(ws, mid, 2.5)

            ok, mid = await click_text(ws, "Issue & Return", '[data-testid="stSidebar"] label', mid)
            assert ok
            mid = await wait_idle(ws, mid, 2.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "07_issue_return.png", mid)

            ok, mid = await click_text(ws, "Reports & Analytics", '[data-testid="stSidebar"] label', mid)
            assert ok
            mid = await wait_idle(ws, mid, 3.5)
            mid += 1
            await save_shot(ws, SHOTS_DIR / "08_reports_charts.png", mid)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(main())
