"""Exercise file upload -> mocked OCR -> verified input -> rendered geometry."""
import io
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright, expect
from sgk_geometry_fixtures import USER_SYMMETRY_CASE, OCR_VISIBLE_REGION

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8508"

def run(browser):
    buf = io.BytesIO()
    Image.new("RGB", (160, 60), "white").save(buf, format="PNG")
    for manual_note in (False, True):
        page = browser.new_page(viewport={"width":1440, "height":900})
        try:
            page.route("https://www.geogebra.org/**", lambda route: route.abort())
            page.goto(URL, wait_until="domcontentloaded")
            page.get_by_role("button", name="Bắt đầu học ngay").click(timeout=45000)
            page.get_by_text("📷 Tải ảnh đề toán", exact=True).click(timeout=15000)
            page.locator('input[type="file"]').set_input_files({
                "name":"synthetic.png", "mimeType":"image/png", "buffer":buf.getvalue()})
            page.get_by_text("Ảnh đã che thông tin cá nhân; em đồng ý gửi ảnh đề đến Gemini để đọc nội dung.", exact=True).click(timeout=15000)
            page.get_by_role("button", name="🔎 Đọc đề từ ảnh bằng Gemini").click(timeout=15000)
            text = page.get_by_role("textbox", name="✍️ Đề bài đã nhận dạng — em đọc lại và sửa cho đúng")
            expect(text).to_have_value(USER_SYMMETRY_CASE, timeout=15000)
            note = page.get_by_role("textbox", name="🧭 Mô tả hình vẽ (nếu có) — em kiểm tra và bổ sung")
            expect(note).to_have_value("")
            if manual_note:
                note.fill(OCR_VISIBLE_REGION)
            page.get_by_text("Em xác nhận đã đối chiếu toàn bộ đề, số liệu và hình với ảnh gốc.", exact=True).click()
            page.get_by_role("button", name="🚀 Bắt đầu trao đổi với gia sư").click(timeout=15000)
            page.get_by_text("Bật GeoGebra (tải từ geogebra.org)", exact=True).click(timeout=20000)
            auto = page.locator('iframe[srcdoc*="GGBApplet"][srcdoc*="local-fallback"]')
            expect(auto).to_have_count(1, timeout=15000)
            expect(auto.content_frame.locator("#local-fallback svg")).to_be_visible(timeout=20000)
            expect(page.get_by_role("button", name="🤖 Thử dựng hình bằng AI")).to_have_count(0)
            expect(page.get_by_test_id("stException")).to_have_count(0)
            print(f"Verified image upload and geometry (manual absence note={manual_note}): PASS", flush=True)
        finally:
            page.close()

if __name__ == "__main__":
    with open("/tmp/sgk-ocr-mock-server.log", "w+") as log:
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run",
            str(ROOT / "tests/sgk_ocr_mock_app.py"), "--server.headless", "true",
            "--server.address", "127.0.0.1", "--server.port", "8508",
            "--browser.gatherUsageStats", "false"], cwd=ROOT, stdout=log, stderr=log)
        try:
            for attempt in range(30):
                try:
                    with urllib.request.urlopen(URL + "/_stcore/health", timeout=2) as resp:
                        if resp.status == 200: break
                except OSError: time.sleep(1)
            else: raise RuntimeError("Mock Streamlit server did not start")
            with sync_playwright() as p:
                exe = os.environ.get("V75_CHROMIUM")
                b = p.chromium.launch(headless=True, args=["--no-sandbox"],
                     **({"executable_path":exe} if exe else {}))
                try: run(b)
                finally: b.close()
        except Exception:
            log.seek(0)
            print(log.read(), flush=True)
            raise
        finally:
            proc.terminate()
            proc.wait(timeout=15)
