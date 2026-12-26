"""V7.5 rendered student and teacher flow at desktop/phone. All inputs synthetic."""
import csv
import io
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research_protocol_v71 import planned_rows, COLUMNS, inspect_cohort
from research_data_v59 import RUBRIC_KEYS
from research_readiness_v75 import descriptive_text
from test_v75_geometry_hotfix import PROBLEM as LIVE_GEOMETRY_PROBLEM
from test_v75_practice_geometry_v758 import PROBLEMS as PRACTICE_PROBLEMS

URL=os.environ.get("V75_TEST_URL","http://127.0.0.1:8507")
OUT=Path(os.environ.get("V75_SCREENSHOTS","/tmp/v75-ui-screenshots"));OUT.mkdir(parents=True,exist_ok=True)
PASSWORD=os.environ.get("ADMIN_PASSWORD","synthetic-v75-only")
REV="a2f0210b"
PROBLEM="Cho đường tròn (K; 7 cm). Lấy điểm M sao cho KM = 4 cm. Xác định vị trí của điểm M đối với đường tròn (K)."

def shot(page,name,width):
    assert page.get_by_test_id("stException").count()==0
    assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")
    page.screenshot(path=OUT/f"{name}_{width}.png")

def nav(page,label,mobile):
    sidebar=page.get_by_test_id("stSidebar")
    expand=page.locator('[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapsedControl"]')
    if expand.is_visible():expand.click()
    button=sidebar.get_by_role("button",name=label,exact=True)
    expect(button).to_be_in_viewport(timeout=15000);button.click()
    if mobile:
        collapse=sidebar.locator('[data-testid="stCollapseSidebarButton"],[data-testid="stSidebarCollapseButton"]')
        if collapse.is_visible():collapse.click()
        expect(expand).to_be_visible(timeout=15000)

def fixture():
    rows=planned_rows("synthetic","TEST01",40,REV)
    for i,scores in [(0,[1,1,1,0,1]),(1,[2,2,3,2,3]),(2,[0]*5)]:
        rows[i].update(zip(RUBRIC_KEYS,map(str,scores)))
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=COLUMNS);w.writeheader();w.writerows(rows)
    return f.getvalue().encode("utf-8-sig")

def reported_geometry(page,width):
    """Exercise the reported text through Streamlit, not just parser calls.
    The real external GeoGebra script is deliberately blocked in CI; verify
    that the verified automatic construction (not blank manual mode) is
    actually delivered to the iframe. The live applet is a separate check.
    """
    page.route("https://www.geogebra.org/apps/deployggb.js",lambda route:route.abort())
    page.get_by_role("button",name="Bắt đầu học ngay").click()
    box=page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm")
    expect(box).to_be_visible(timeout=15000)
    box.fill(LIVE_GEOMETRY_PROBLEM)
    page.get_by_role("button",name="🚀 Bắt đầu trao đổi với gia sư").click()
    expect(page.locator('.v74-stage[aria-current="step"] strong')).to_have_text("T1",timeout=20000)
    ggb=page.get_by_text("Bật GeoGebra (tải từ geogebra.org)",exact=True)
    expect(ggb).to_be_visible(timeout=15000)
    ggb.click()
    expect(page.get_by_text("Tự dựng hình",exact=True)).to_be_visible(timeout=15000)
    expect(page.get_by_text("Chưa đủ dữ kiện kiểm chứng để tự dựng hình.",exact=True)).to_have_count(0)
    expect(page.get_by_text("Hình tự dựng chưa được kiểm chứng.",exact=True)).to_have_count(0)
    iframe=page.locator('iframe[srcdoc*="c=Circle(O,5)"][srcdoc*="q2=Segment((0,0),(0,3))"][srcdoc*="l1=Line((-6.5,3),(6.5,3))"]')
    expect(iframe).to_have_count(1,timeout=15000)
    assert page.get_by_test_id("stException").count()==0
    expect(iframe.content_frame.locator('#local-fallback svg')).to_be_visible(timeout=20000)
    expect(iframe.content_frame.locator('#status')).to_contain_text('hình tĩnh dự phòng')
    print(f"V7.5.7 reported geometry iframe {width}: PASS (external applet not exercised)",flush=True)

def practice_geometry(page,width,index):
    page.route("https://www.geogebra.org/apps/deployggb.js",lambda route:route.abort())
    page.get_by_role("button",name="Bắt đầu học ngay").click()
    box=page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm")
    expect(box).to_be_visible(timeout=15000)
    box.fill(PRACTICE_PROBLEMS[index])
    page.get_by_role("button",name="🚀 Bắt đầu trao đổi với gia sư").click()
    expect(page.locator('.v74-stage[aria-current="step"] strong')).to_have_text("T1",timeout=20000)
    ggb=page.get_by_text("Bật GeoGebra (tải từ geogebra.org)",exact=True)
    expect(ggb).to_be_visible(timeout=15000)
    ggb.click()
    # The iframe includes the real command payload; external JS is deliberately
    # blocked in CI. Test each independent view as actually selected in the UI.
    scenarios=[
        [(None,('I=(0,0)','Z=(5,0)','s1=Segment(I,X)'))],
        [(None,('c=Circle(I,4)','s2=Segment(I,F)','s3=Segment(I,G)'))],
        [(None,('c=Circle(O,10)','s2=Segment(O,B)')),('Hình vành khuyên (yêu cầu thứ hai)',('c=Circle(O,10)','c2=Circle(O,4)'))],
        [(None,('c=Circle(I,6)','Q=(10,0)','s4=Segment(Q,X)'))],
        [(None,('c=Circle(O,8)','c2=Circle(P,3)','P=(4,0)')),('Hai tâm cách 5 cm',('c=Circle(O,8)','c2=Circle(P,3)','P=(5,0)')),('Hai tâm cách 12 cm',('c=Circle(O,8)','c2=Circle(P,3)','P=(12,0)'))],
    ]
    for option,needles in scenarios[index]:
        if option: page.get_by_text(option,exact=True).click()
        iframe=page.locator('iframe'+''.join(f'[srcdoc*="{needle}"]' for needle in needles))
        expect(iframe).to_have_count(1,timeout=20000)
        if index==1:
            assert r"42\u00b0" in iframe.get_attribute("srcdoc") and r"58\u00b0" in iframe.get_attribute("srcdoc")
        if index==2 and option is None:
            assert r"72\u00b0" in iframe.get_attribute("srcdoc")
        assert page.get_by_text("Chưa đủ dữ kiện kiểm chứng để tự dựng hình.",exact=True).count()==0
        assert page.get_by_text("Hình tự dựng chưa được kiểm chứng.",exact=True).count()==0
        assert page.get_by_test_id("stException").count()==0
    if index == 0:
        # Actual student UI regression: short, natural responses over
        # multiple reruns, with the verified P1 construction still in place.
        chat_input = page.get_by_test_id("stChatInput").get_by_role("textbox")
        for step, expected in [
            ("Em chưa biết", "IZ bằng bao nhiêu"),
            ("5cm", "có cùng thuộc đường tròn tâm I không"),
            ("thuộc 1 đường tròn", "Bán kính của đường tròn tâm I bằng bao nhiêu"),
            ("5cm", "Bài giải đã hoàn thành"),
        ]:
            chat_input.fill(step)
            chat_input.press("Enter")
            expect(page.get_by_test_id("stChatMessage").last).to_contain_text(expected,timeout=20000)
        expect(page.get_by_role("status").filter(has_text="Bài học đã hoàn thành sau khi đối chiếu dữ kiện và lời giải.")).to_be_visible(timeout=15000)
        expect(chat_input).to_be_disabled(timeout=15000)
        expect(page.locator('iframe[srcdoc*="I=(0,0)"][srcdoc*="Z=(5,0)"][srcdoc*="s1=Segment(I,X)"]')).to_have_count(1,timeout=15000)
        shot(page,"p1_completion_no_loop",width)
        print(f"V7.5.11 P1 short answers, actual completion and disabled chat {width}: PASS",flush=True)
    print(f"V7.5.8 P{index+1} {width}: {len(scenarios[index])} rendered iframe payload(s) PASS",flush=True)

def student(page,width):
    page.get_by_role("button",name="Bắt đầu học ngay").click()
    expect(page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm")).to_be_visible(timeout=15000)
    page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm").fill(PROBLEM)
    page.get_by_role("button",name="🚀 Bắt đầu trao đổi với gia sư").click()
    expect(page.locator('.v74-stage[aria-current="step"] strong')).to_have_text("T1",timeout=20000)
    input=page.get_by_test_id("stChatInput").get_by_role("textbox")
    for step,stage,expected in [("Em chưa biết bắt đầu.","T1","KM và bán kính"),
            ("Em kết luận điểm M nằm ngoài đường tròn (K).","T2","chưa phù hợp"),
            ("Em kết luận điểm M nằm trong đường tròn (K).","T2","đúng với dữ kiện"),
            ("Em muốn trình bày lời giải.","T3","tự viết một câu")]:
        input.fill(step);input.press("Enter")
        expect(page.get_by_test_id("stChatMessage").last).to_contain_text(expected,timeout=20000)
        expect(page.locator('.v74-stage[aria-current="step"] strong')).to_have_text(stage,timeout=15000)
    assert page.get_by_text("V5.3 DEBUG",exact=False).count()==0
    page.locator("#v74-chat").scroll_into_view_if_needed()
    shot(page,"student_t3",width)

def teacher(page,width):
    mobile=width<500
    nav(page,"Góc giáo viên",mobile)
    expect(page.get_by_role("textbox",name="Mật khẩu giáo viên")).to_be_visible(timeout=20000)
    expect(page.get_by_text("V7.5 – Chuẩn bị thực nghiệm và kiểm tra kế hoạch",exact=True)).to_have_count(0)
    page.get_by_role("textbox",name="Mật khẩu giáo viên").fill(PASSWORD)
    page.get_by_role("button",name="Đăng nhập",exact=True).click()
    expect(page.get_by_role("tab")).to_have_count(6,timeout=20000)
    page.get_by_role("tab",name="📈 KHKT: minh chứng ẩn danh").click()
    rev=page.get_by_role("textbox",name="Mã phiên bản cố định của đợt")
    rev.fill(REV);rev.press("Enter")
    expect(page.locator(f".st-key-v71_template_synthetic_TEST01_1_{REV}")).to_be_visible(timeout=15000)
    n=page.get_by_role("spinbutton",name="Số mã HS dự kiến")
    n.fill("40");n.press("Enter")
    expect(page.locator(f".st-key-v71_template_synthetic_TEST01_40_{REV}")).to_be_visible(timeout=15000)
    page.get_by_text("V7.5 – Chuẩn bị thực nghiệm và kiểm tra kế hoạch",exact=True).click()
    expect(page.get_by_text("20 mã A trước/B sau · 20 mã B trước/A sau · 80 dòng CSV.",exact=False)).to_be_visible(timeout=15000)
    preparation=page.locator(f".st-key-v75_preparation_synthetic_TEST01_40_{REV}").get_by_role("button")
    expect(preparation).to_be_visible()
    with page.expect_download() as dl:preparation.click()
    text=Path(dl.value.path()).read_text(encoding="utf-8")
    assert "GIẢ LẬP" in text and "80" in text and "HS01" not in text and REV in text
    page.get_by_text("V7.5 – Chuẩn bị thực nghiệm và kiểm tra kế hoạch",exact=True).scroll_into_view_if_needed()
    shot(page,"preparation_40",width)
    raw=fixture()
    upload=page.get_by_test_id("stFileUploader").filter(has_text="Nhập lại bảng V7.1 đã chấm").locator("input[type=file]")
    upload.set_input_files({"name":"V75_SYNTHETIC_ONLY.csv","mimeType":"text/csv","buffer":raw})
    expect(page.get_by_text("Tệp đúng cấu trúc, đúng đợt và phân công mẫu đề.",exact=True)).to_be_visible(timeout=20000)
    page.get_by_text("V7.5 – Báo cáo mô tả và giới hạn",exact=True).click()
    expect(page.get_by_text("1/40 (2.5%)",exact=False)).to_be_visible(timeout=15000)
    btn=page.locator(f".st-key-v75_descriptive_synthetic_TEST01_40_{REV}").get_by_role("button")
    expect(btn).to_be_visible()
    with page.expect_download() as dl:btn.click()
    assert Path(dl.value.path()).read_text(encoding="utf-8")==descriptive_text(inspect_cohort(raw,"synthetic","TEST01",40,REV))
    page.get_by_text("V7.5 – Báo cáo mô tả và giới hạn",exact=True).scroll_into_view_if_needed()
    shot(page,"descriptive",width)
    # Real mode: preparation is allowed, but scoring/import remains locked.
    page.get_by_text("Thực nghiệm học sinh",exact=True).click()
    expect(page.get_by_text("Chỉ tiếp tục khi có sự chấp thuận của trường",exact=False)).to_be_visible(timeout=15000)
    batch=page.get_by_role("textbox",name="Mã đợt (không chứa thông tin cá nhân)")
    expect(batch).to_have_value("")
    batch.fill("DOT01");batch.press("Enter")
    expect(page.get_by_text("Loại dữ liệu hoặc mã đợt không hợp lệ",exact=False)).to_have_count(0,timeout=15000)
    rev=page.get_by_role("textbox",name="Mã phiên bản cố định của đợt");rev.fill(REV);rev.press("Enter")
    expect(page.get_by_text("Tôi đã kiểm tra các điều kiện trên cho đợt này và cam kết chỉ nhập điểm thực, không dùng điểm giả lập",exact=True)).to_be_visible(timeout=15000)
    expect(page.get_by_role("button",name="Tải bảng kế hoạch và chấm điểm CSV")).to_have_count(0)
    expect(page.get_by_text("V7.5 – Chuẩn bị thực nghiệm và kiểm tra kế hoạch",exact=True)).to_be_visible()
    page.get_by_role("button",name="Đăng xuất khu vực giáo viên").click()
    expect(page.get_by_role("textbox",name="Mật khẩu giáo viên")).to_be_visible(timeout=15000)

def chapter_v_outage(browser,width):
    from circle_curriculum import EXERCISES
    from geometry_diagram_v57 import match_diagram
    from geometry_geogebra_v60 import construction_options, render_geogebra
    page=browser.new_page(viewport={"width":min(width,650),"height":440})
    page.route("https://www.geogebra.org/**",lambda route:route.abort())
    count=0
    try:
        for exercise in EXERCISES:
            problem=exercise["problem"]
            for spec in construction_options(problem,match_diagram(problem,[exercise["lesson"]])).values():
                if spec.get("kind")!="structured" or not spec.get("chapter_v_repair"):
                    continue
                page.goto("about:blank")  # fresh JS realm for each figure
                page.set_content(render_geogebra(spec),wait_until="load")
                expect(page.locator("#local-fallback svg")).to_be_visible(timeout=20000)
                expect(page.locator("#measurements .point-name")).to_have_count(len(spec["points"]))
                expect(page.locator("#status")).to_contain_text("hình tĩnh dự phòng")
                count+=1
        assert count==30,count
        print(f"Chapter V geometry outage, {count} verified static drawings at {width}: PASS",flush=True)
    finally:
        page.close()

if __name__=="__main__":
    with sync_playwright() as p:
        exe=os.environ.get("V75_CHROMIUM")
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"],**({"executable_path":exe} if exe else {}))
        for width,height in [(1440,900),(390,844)]:
            chapter_v_outage(browser,width)
            page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1,accept_downloads=True)
            page.goto(URL,wait_until="domcontentloaded")
            expect(page.get_by_role("button",name="Bắt đầu học ngay")).to_be_visible(timeout=45000)
            reported_geometry(page,width)
            page.close()
            for index in range(len(PRACTICE_PROBLEMS)):
                page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
                page.goto(URL,wait_until="domcontentloaded")
                expect(page.get_by_role("button",name="Bắt đầu học ngay")).to_be_visible(timeout=45000)
                practice_geometry(page,width,index)
                page.close()

            page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1,accept_downloads=True)
            page.goto(URL,wait_until="domcontentloaded")
            expect(page.get_by_role("button",name="Bắt đầu học ngay")).to_be_visible(timeout=45000)
            student(page,width);teacher(page,width)
            print(f"V7.5 browser {width}x{height}: PASS",flush=True)
            page.close()
        browser.close()
