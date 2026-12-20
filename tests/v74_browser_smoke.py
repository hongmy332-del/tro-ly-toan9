"""V7.4 browser release gate, isolated local synthetic app only."""
import csv
import io
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research_protocol_v71 import planned_rows, COLUMNS, cohort_template
from research_data_v59 import RUBRIC_KEYS

URL = os.environ.get("V74_TEST_URL", "http://127.0.0.1:8507")
PASSWORD = os.environ.get("ADMIN_PASSWORD", "synthetic-v74-only")
OUT = Path(os.environ.get("V74_SCREENSHOTS", "/tmp/v74-ui-screenshots"))
OUT.mkdir(parents=True, exist_ok=True)
FIXED = "eaae0283"
PROBLEM = "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), OO' = 2 cm. Hai đường tròn có mấy điểm chung? Vì sao?"


def csv_fixture():
    rows = planned_rows("synthetic", "TEST01", 3, FIXED)
    for i, scores in [(0,[1,1,1,0,1]), (1,[2,2,3,2,3]), (2,[0]*5)]:
        rows[i].update(zip(RUBRIC_KEYS, map(str,scores)))
    f = io.StringIO(newline="")
    w = csv.DictWriter(f,fieldnames=COLUMNS); w.writeheader(); w.writerows(rows)
    return f.getvalue().encode("utf-8-sig")


def healthy(page):
    assert page.get_by_test_id("stException").count() == 0
    assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")


def nav(page, label, mobile):
    sidebar=page.get_by_test_id("stSidebar")
    button=sidebar.get_by_role("button",name=label,exact=True)
    expand=page.locator('[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapsedControl"]')
    if expand.is_visible():
        expand.click()
    expect(button).to_be_in_viewport(timeout=10000)
    button.click()
    if mobile:
        collapse=sidebar.locator('[data-testid="stCollapseSidebarButton"],[data-testid="stSidebarCollapseButton"]')
        if collapse.is_visible(): collapse.click()


def shot(page, name, width):
    healthy(page)
    page.screenshot(path=OUT/f"{name}_{width}.png")


def check_bounds(page, locator, width):
    expect(locator).to_be_visible(timeout=20000)
    box = locator.bounding_box(); assert box and box["width"] > 0
    assert box["x"]>=-2 and box["x"]+box["width"]<=width+2, (width,box)


def teacher(page, width, mobile):
    nav(page,"Góc giáo viên",mobile)
    expect(page.get_by_role("heading",name="Góc giáo viên",exact=True)).to_be_visible(timeout=20000)
    expect(page.get_by_role("textbox",name="Mật khẩu giáo viên")).to_be_visible()
    expect(page.get_by_role("tab")).to_have_count(0)
    shot(page,"teacher_login",width)
    page.get_by_role("textbox",name="Mật khẩu giáo viên").fill(PASSWORD)
    page.get_by_role("button",name="Đăng nhập",exact=True).click()
    expect(page.get_by_role("tab")).to_have_count(6,timeout=20000)
    page.get_by_role("tab",name="📈 KHKT: minh chứng ẩn danh").click()
    expect(page.get_by_text("V7.1 – Quản lý đợt thực nghiệm",exact=True)).to_be_visible(timeout=15000)
    page.get_by_role("textbox",name="Mã phiên bản cố định của đợt").fill(FIXED)
    page.get_by_role("textbox",name="Mã phiên bản cố định của đợt").press("Enter")
    expect(page.locator(f".st-key-v71_template_synthetic_TEST01_1_{FIXED}")).to_be_visible(timeout=15000)
    page.get_by_role("spinbutton",name="Số mã HS dự kiến").fill("3")
    page.get_by_role("spinbutton",name="Số mã HS dự kiến").press("Enter")
    template_button=page.locator(f".st-key-v71_template_synthetic_TEST01_3_{FIXED}").get_by_role("button",name="Tải bảng kế hoạch và chấm điểm CSV")
    expect(template_button).to_be_visible(timeout=15000)
    with page.expect_download() as download:
        template_button.click()
    payload=Path(download.value.path()).read_bytes()
    assert payload==cohort_template("synthetic","TEST01",3,FIXED), payload.decode("utf-8-sig")
    file_input=page.get_by_test_id("stFileUploader").filter(has_text="Nhập lại bảng V7.1 đã chấm").locator('input[type=file]')
    file_input.set_input_files({"name":"V74_SYNTHETIC_ONLY.csv","mimeType":"text/csv","buffer":csv_fixture()})
    expect(page.get_by_text("Tệp đúng cấu trúc, đúng đợt và phân công mẫu đề.",exact=True)).to_be_visible(timeout=20000)
    metrics = page.get_by_test_id("stMetric").filter(visible=True)
    for label,value in [("Dự kiến","3"),("Có điểm trước","2"),("Có điểm sau","1"),("Có đủ cặp","1"),("TB trước /15","4.00"),("TB sau /15","12.00"),("Chênh lệch quan sát","+8.00")]:
        metric=metrics.filter(has_text=label)
        expect(metric.get_by_test_id("stMetricValue")).to_have_text(value,timeout=10000)
    expect(page.get_by_text("Biểu đồ mô tả rubric trên cùng các cặp đủ điểm; không suy ra tác động nhân quả.",exact=True)).to_be_visible(timeout=15000)
    page.get_by_text("Mức độ đầy đủ dữ liệu",exact=True).scroll_into_view_if_needed()
    shot(page,"teacher_results",width)
    with page.expect_download() as export:
        page.get_by_role("button",name="Xuất tổng hợp đợt (CSV, không mã HS)").click()
    summary=Path(export.value.path()).read_bytes().decode("utf-8-sig")
    assert "HS01" not in summary and "synthetic" in summary and FIXED in summary
    # Study mode must still block template until the scoped consent is checked.
    page.get_by_text("Thực nghiệm học sinh",exact=True).click()
    expect(page.get_by_text("Chỉ tiếp tục khi có sự chấp thuận của trường",exact=False)).to_be_visible(timeout=15000)
    expect(page.get_by_role("textbox",name="Mã đợt (không chứa thông tin cá nhân)")).to_have_value("")
    page.get_by_role("textbox",name="Mã đợt (không chứa thông tin cá nhân)").fill("DOT01")
    page.get_by_role("textbox",name="Mã đợt (không chứa thông tin cá nhân)").press("Enter")
    expect(page.get_by_text("Loại dữ liệu hoặc mã đợt không hợp lệ",exact=False)).to_have_count(0,timeout=15000)
    page.get_by_role("textbox",name="Mã phiên bản cố định của đợt").fill(FIXED)
    page.get_by_role("textbox",name="Mã phiên bản cố định của đợt").press("Enter")
    expect(page.get_by_text("Tôi đã kiểm tra các điều kiện trên cho đợt này và cam kết chỉ nhập điểm thực, không dùng điểm giả lập",exact=True)).to_be_visible(timeout=10000)
    expect(page.get_by_role("button",name="Tải bảng kế hoạch và chấm điểm CSV")).to_have_count(0)
    # No real consent is asserted, no real study data entered.
    page.get_by_role("button",name="Đăng xuất khu vực giáo viên").click()
    expect(page.get_by_role("textbox",name="Mật khẩu giáo viên")).to_be_visible(timeout=15000)
    expect(page.get_by_role("tab")).to_have_count(0)
    healthy(page)


with sync_playwright() as p:
    executable=os.environ.get("V74_CHROMIUM")
    options={"executable_path":executable} if executable else {}
    browser=p.chromium.launch(headless=True,args=["--no-sandbox"],**options)
    for width,height in [(1440,900),(1024,768),(390,844),(360,800)]:
        mobile=width<500
        page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1,accept_downloads=True)
        page.goto(URL,wait_until="domcontentloaded")
        expect(page.get_by_role("button",name="Bắt đầu học ngay")).to_be_visible(timeout=45000)
        assert page.locator(".v73-headline").evaluate("e=>getComputedStyle(e).color") == "rgb(255, 255, 255)"
        shot(page,"home",width)
        page.get_by_role("button",name="Khám phá học liệu").click()
        check_bounds(page,page.get_by_role("heading",name="Học liệu Chương V – Đường tròn"),width)
        expect(page.get_by_text("Bài 13 · Mở đầu về đường tròn",exact=False)).to_be_visible()
        shot(page,"library",width)
        page.get_by_role("button",name="Vào gia sư để luyện tập").click()
        expect(page.get_by_role("heading",name="Chọn đề toán để bắt đầu")).to_be_visible(timeout=15000)
        check_bounds(page,page.get_by_role("heading",name="Gia sư Đường tròn",exact=True),width)
        expect(page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm")).to_be_visible(timeout=15000)
        shot(page,"tutor_setup",width)
        page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm").fill(PROBLEM)
        page.get_by_role("button",name="🚀 Bắt đầu trao đổi với gia sư").click()
        expect(page.locator('.v74-stage[aria-current="step"] strong')).to_have_text("T1",timeout=20000)
        check_bounds(page,page.locator("#v74-problem"),width)
        check_bounds(page,page.locator("#v74-chat"),width)
        assert page.locator(".st-key-v74_problem_panel").inner_text()==PROBLEM
        expect(page.get_by_text("Hình vẽ hỗ trợ",exact=True)).to_be_visible()
        # GeoGebra is not enabled and the native validated fallback is rendered.
        expect(page.get_by_text("Bật GeoGebra (tải từ geogebra.org)",exact=True)).to_be_visible()
        expect(page.locator(".st-key-v74_geometry_panel iframe")).to_have_count(1)
        assert not page.get_by_role("checkbox",name="Bật GeoGebra (tải từ geogebra.org)").is_checked()
        if mobile:
            a=page.locator("#v74-problem").bounding_box();b=page.locator("#v74-chat").bounding_box()
            assert a["y"]<b["y"], (width,a,b)
        page.locator("#v74-problem").scroll_into_view_if_needed();shot(page,"tutor_work",width)
        # Jump link is native in-page navigation. Verify it actually lands near chat.
        page.get_by_role("link",name="Hội thoại",exact=True).click()
        expect(page.locator("#v74-chat")).to_be_in_viewport(timeout=10000)
        assert page.locator("#v74-chat").bounding_box()["y"] >= 56
        shot(page,"tutor_chat",width)
        nav(page,"Nhật ký cá nhân",mobile)
        expect(page.get_by_role("heading",name="Nhật ký cá nhân",exact=True)).to_be_visible(timeout=15000)
        expect(page.get_by_text(PROBLEM,exact=True)).to_be_visible()
        shot(page,"journal",width)
        page.get_by_role("button",name="Quay lại gia sư").click()
        expect(page.locator(".st-key-v74_problem_panel")).to_have_text(PROBLEM,timeout=15000)
        nav(page,"Hướng dẫn",mobile)
        expect(page.get_by_role("heading",name="Hướng dẫn sử dụng")).to_be_visible(timeout=15000)
        shot(page,"guide",width)
        if width in (1440,390): teacher(page,width,mobile)
        else:
            nav(page,"Góc giáo viên",mobile)
            expect(page.get_by_role("textbox",name="Mật khẩu giáo viên")).to_be_visible(timeout=15000)
            shot(page,"teacher_login",width)
        print(f"V7.4 browser {width}x{height}: PASS",flush=True)
        page.close()
    browser.close()
