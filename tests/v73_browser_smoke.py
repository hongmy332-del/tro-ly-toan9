"""Rendered browser checks for the V7.3 approved home; local synthetic app only."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

URL = os.environ.get("V73_TEST_URL", "http://127.0.0.1:8507")
OUT = Path(os.environ.get("V73_SCREENSHOTS", "/tmp/v73-ui-screenshots"))
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    executable = os.environ.get("V73_CHROMIUM")
    options = {"executable_path": executable} if executable else {}
    browser = p.chromium.launch(headless=True, args=["--no-sandbox"], **options)
    for width, height in [(1440, 900), (1024, 768), (390, 844), (360, 800)]:
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(URL, wait_until="domcontentloaded")
        expect(page.get_by_role("button", name="Bắt đầu học ngay")).to_be_visible(timeout=45000)
        expect(page.locator(".v73-stats")).to_be_visible()
        expect(page.locator(".st-key-v74_home .v73-phase-desc")).to_have_text([
            "Em chưa biết bắt đầu từ đâu.", "Em muốn kiểm tra cách giải của mình.",
            "Em muốn tự hoàn thiện lời giải."])
        expect(page.locator(".v73-stats")).to_contain_text("3 cách hỗ trợ học tập")
        expect(page.locator(".foot, .v73-small-note")).to_have_count(0)
        if width == 1440:
            sidebar = page.get_by_test_id("stSidebar")
            expect(sidebar.get_by_text("Phiên bản 7.6.2", exact=True)).to_be_visible()
            expect(sidebar.get_by_text("Mã bản triển khai:", exact=False)).not_to_be_visible()
        page.evaluate("document.fonts.ready")
        assert page.locator(".v73-hero-art").evaluate("(e) => e.complete && e.naturalWidth > 0")
        assert page.locator(".v73-topic-art").evaluate("(e) => e.complete && e.naturalWidth > 0")
        assert page.locator(".v73-headline").evaluate("(e) => getComputedStyle(e).fontFamily.includes('Be Vietnam Pro')")
        assert page.evaluate("document.fonts.check('700 18px Be Vietnam Pro', 'Đường tròn')")
        assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")
        for label in ["Bắt đầu học ngay", "Khám phá học liệu", "Tìm hướng giải", "Kiểm chứng lập luận", "Tự trình bày", "Xem học liệu"]:
            button = page.get_by_role("button", name=label, exact=True)
            expect(button).to_be_visible()
            box = button.bounding_box()
            assert box and box["width"] >= 40 and box["height"] >= 28, (width, label, box)
            assert box["x"] >= -2 and box["x"] + box["width"] <= width + 2, (width, label, box)
        page.screenshot(path=OUT / f"home_{width}.png")
        if width < 500:
            page.get_by_role("button", name="Xem học liệu", exact=True).scroll_into_view_if_needed()
            page.screenshot(path=OUT / f"home_{width}_lower.png")
        page.get_by_role("button", name="Khám phá học liệu").click()
        expect(page.get_by_role("heading", name="Học liệu Chương V – Đường tròn")).to_be_visible(timeout=15000)
        expect(page.get_by_text("Bài 13 · Mở đầu về đường tròn", exact=False)).to_be_visible()
        if width == 1440:
            page.screenshot(path=OUT / "library_1440.png")
        page.get_by_role("button", name="Vào gia sư để luyện tập").click()
        expect(page.get_by_text("Chọn đề toán để bắt đầu", exact=True)).to_be_visible(timeout=15000)
        if width == 1440:
            page.screenshot(path=OUT / "tutor_1440.png")
        assert page.get_by_test_id("stException").count() == 0
        print(f"V7.3 browser {width}x{height}: PASS", flush=True)
        page.close()
    browser.close()
