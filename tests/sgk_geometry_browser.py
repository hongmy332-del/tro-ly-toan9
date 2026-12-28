"""Render every new SGK view in a real Chromium, with GeoGebra outage simulated."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright, expect
from sgk_geometry_fixtures import CASES, EMPTY_IMAGE_NOTE, OCR_NO_DIAGRAM_NOTE, USER_SYMMETRY_CASE, OCR_VISIBLE_REGION
from geometry_geogebra_v60 import construction_options, render_geogebra, measurement_layout_geometry
from geometry_diagram_v57 import match_diagram
from interlesson_router_v56 import detect_linked_lessons

def scaled_applet(browser):
    """Emulate a GeoGebra logical view scaled inside a narrow Streamlit frame."""
    page=browser.new_page(viewport={"width":224,"height":440},device_scale_factor=2)
    try:
        page.route("https://www.geogebra.org/**",lambda route:route.fulfill(
            content_type="application/javascript",body="""
            window.GGBApplet=function(params){
              this.inject=id=>{
                const host=document.getElementById(id);
                host.style.cssText="width:220px;height:300px;position:relative";
                host.innerHTML='<div style="position:absolute;left:1px;top:1px;transform-origin:0 0;transform:scale(.84)"><canvas style="display:block;width:258px;height:354px" width="516" height="708"></canvas></div>';
                const points={};
                const api={
                  evalCommand(cmd){
                    const [name,rhs]=cmd.split('=');
                    if(/^[A-Z]$/.test(name)) points[name]=rhs.slice(1,-1).split(',').map(Number);
                    return true;
                  },
                  getObjectType:n=>points[n]?'point':'segment',
                  getXcoord:n=>points[n][0],getYcoord:n=>points[n][1],
                  getViewProperties:()=>({width:258,height:354,invXscale:api.scale,invYscale:api.scale}),
                  setCoordSystem(l,r,b,t){
                    api.scale=(r-l)/258;
                    const c=host.querySelector('canvas').getContext('2d');
                    c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,258,354);
                    for(const [x,y] of Object.values(points)){
                      c.beginPath();c.arc((x-l)/api.scale,(t-y)/api.scale,3,0,2*Math.PI);c.fill();
                    }
                    window.projected=Object.fromEntries(Object.entries(points).map(([n,[x,y]])=>[n,[(x-l)/api.scale,(t-y)/api.scale]]));
                  }
                };
                params.appletOnLoad(new Proxy(api,{get:(obj,k)=>obj[k]??(()=>{})}));
              }
            };
            """))
        spec=next(iter(construction_options(CASES[9]).values()))
        assert {("O","B"),("O","C")} <= set(spec["segments"])
        page.set_content(render_geogebra(spec))
        expect(page.locator('#fit')).to_be_enabled(timeout=6000)
        def check():
            expect(page.locator('#ggb canvas')).to_be_visible()
            page.wait_for_function("""()=>{
              const c=document.querySelector('#ggb canvas').getBoundingClientRect();
              const a=document.querySelector('#measurements polyline[stroke="#1e69aa"]');
              if(!a || !a.getScreenCTM())return false;
              const point=n=>[c.x+projected[n][0]*c.width/258,c.y+projected[n][1]*c.height/354];
              const coincides=(i,n)=>{
                const p=a.points.getItem(i).matrixTransform(a.getScreenCTM());
                const [x,y]=point(n);return Math.hypot(p.x-x,p.y-y)<1;
              };
              const names=Array.from(document.querySelectorAll('.point-name'));
              return coincides(0,'B') && coincides(a.points.length-1,'C') &&
                names.length===4 && names.every(el=>{
                  const r=el.getBoundingClientRect(),[x,y]=point(el.textContent);
                  return Math.hypot(r.x+r.width/2-x,r.y+r.height/2-y)<26;
                });
            }""",timeout=2500)
        check()
        page.locator('#fit').click()
        check()
        page.evaluate("document.querySelector('#ggb canvas').parentElement.style.transform='scale(.72)'")
        check()
        print("Scaled applet arc endpoints and point labels before/after fit and resize: PASS",flush=True)
    finally:page.close()

def run(browser):
    failures=[];count=0
    for width in (650,390):
        page=browser.new_page(viewport={"width":width,"height":440})
        page.route("https://www.geogebra.org/**",lambda route:route.abort())
        for n,p in CASES.items():
            options=construction_options(p,match_diagram(p,detect_linked_lessons(p)["lessons"]))
            for view,s in options.items():
                if not s.get("sgk_case"):continue
                try:
                    page.goto("about:blank")
                    page.set_content(render_geogebra(s),wait_until="load")
                    expect(page.locator("#local-fallback svg")).to_be_visible(timeout=3500)
                    expect(page.locator("#measurements .point-name")).to_have_count(len(s["points"]))
                    expected=len(measurement_layout_geometry(s)["measurements"])
                    visible=page.locator("#measurements .measurement").evaluate_all("(els)=>els.filter(e=>getComputedStyle(e).visibility==='visible').length")
                    assert visible==expected,f"labels {visible}/{expected}"
                    assert "Một số nhãn" not in page.locator("#status").inner_text()
                    assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")
                    count+=1
                    if n in (13,19,30,31,39,40):
                        out=Path(os.environ.get("SGK_SCREENSHOTS","/tmp/sgk-geometry-screenshots"));out.mkdir(parents=True,exist_ok=True)
                        page.screenshot(path=out/f"sgk_{n}_{width}_{count}.png")
                except Exception as exc:
                    failures.append((n,view,width,str(exc).splitlines()[0]))
        page.close()
    print(f"SGK static outage views: {count} passed; {len(failures)} failed",flush=True)
    for failure in failures:print(failure,flush=True)
    assert not failures,failures
    assert count==104,count

def uploaded_edition_views(browser):
    from scripts.sgk_uploaded_edition_probe import P, ADDITIONAL
    failures=[]; count=0
    for width in (650,390):
        page=browser.new_page(viewport={"width":width,"height":440})
        page.route("https://www.geogebra.org/**",lambda route:route.abort())
        try:
            for name,problem in {**P, **ADDITIONAL}.items():
                options=construction_options(problem,match_diagram(problem,detect_linked_lessons(problem)["lessons"]))
                for view,s in options.items():
                    if not s.get("chapter_geometry"):continue
                    try:
                        page.goto("about:blank")
                        page.set_content(render_geogebra(s),wait_until="load")
                        expect(page.locator("#local-fallback svg")).to_be_visible(timeout=3500)
                        expect(page.locator("#measurements .point-name")).to_have_count(len(s["points"]))
                        expected=len(measurement_layout_geometry(s)["measurements"])
                        assert page.locator("#measurements .measurement").evaluate_all("(els)=>els.filter(e=>getComputedStyle(e).visibility==='visible').length")==expected
                        assert "Một số nhãn" not in page.locator("#status").inner_text()
                        assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")
                        count+=1
                    except Exception as exc:failures.append((name,view,width,str(exc).splitlines()[0]))
        finally:page.close()
    print(f"Uploaded-edition static views: {count} passed; {len(failures)} failed",flush=True)
    assert not failures,failures
    assert count==104,count

def student_flow(browser,url):
    for n,width in [(3,1440),(6,1440),(9,390),(19,390),(23,1440),(40,390),(40,1440)]:
        page=browser.new_page(viewport={"width":width,"height":900})
        try:
            page.route("https://www.geogebra.org/**",lambda route:route.abort())
            page.goto(url,wait_until="domcontentloaded")
            page.get_by_role("button",name="Bắt đầu học ngay").click(timeout=45000)
            problem=CASES[n]
            if n==3:
                problem=USER_SYMMETRY_CASE + " [Mô tả hình vẽ đã được học sinh đối chiếu: " + OCR_VISIBLE_REGION + "]"
            elif n==40 and width==1440:
                problem=problem.split(" Chứng")[0] + " (H.5.46)."
            page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm").fill(problem)
            page.get_by_role("button",name="🚀 Bắt đầu trao đổi với gia sư").click(timeout=15000)
            page.get_by_text("Bật GeoGebra (tải từ geogebra.org)",exact=True).click(timeout=20000)
            iframe=page.locator('iframe[srcdoc*="GGBApplet"][srcdoc*="local-fallback"]')
            expect(iframe).to_have_count(1,timeout=15000)
            expect(iframe.content_frame.locator("#local-fallback svg")).to_be_visible(timeout=20000)
            required={3:list("OABCD"),9:list("OABC"),40:["O","O′","A","B","E","F","I","K"]}
            if n in required:
                labels=iframe.content_frame.locator("#measurements .point-name")
                expected=required[n]
                expect(labels).to_have_count(len(expected))
                assert sorted(labels.all_text_contents())==sorted(expected)
            assert page.get_by_test_id("stException").count()==0
            assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")
            print(f"SGK student journey {n} at {width}: PASS",flush=True)
        finally:page.close()

def general_student_flow(browser,url):
    cases=[
        ("Cho đường tròn tâm K bán kính 6 cm. A và B thuộc (K). Gọi H là trung điểm AB. Gọi M là chân đường vuông góc hạ từ H xuống KA. Nối HM.",1440,"c=Circle(K,6)"),
        ("Cho đường tròn (K), đường thẳng t đi qua K và điểm M thuộc (K) nhưng không thuộc t. Gọi N là điểm đối xứng với M qua t; P và Q lần lượt là điểm đối xứng với M và N qua K. Chứng minh tứ giác MNPQ là hình chữ nhật.",390,"c=Circle(K,4)"),
    ]
    for problem,width,command in cases:
        page=browser.new_page(viewport={"width":width,"height":900})
        try:
            page.route("https://www.geogebra.org/**",lambda route:route.abort())
            page.goto(url,wait_until="domcontentloaded")
            page.get_by_role("button",name="Bắt đầu học ngay").click(timeout=45000)
            page.get_by_role("textbox",name="Nhập nguyên văn đề toán em chưa biết làm").fill(problem+EMPTY_IMAGE_NOTE)
            page.get_by_role("button",name="🚀 Bắt đầu trao đổi với gia sư").click(timeout=15000)
            page.get_by_text("Bật GeoGebra (tải từ geogebra.org)",exact=True).click(timeout=20000)
            iframe=page.locator('iframe[srcdoc*="'+command+'"][srcdoc*="local-fallback"]')
            expect(iframe).to_have_count(1,timeout=15000)
            expect(iframe.content_frame.locator("#local-fallback svg")).to_be_visible(timeout=20000)
            assert page.get_by_test_id("stException").count()==0
            assert page.evaluate("document.body.scrollWidth <= innerWidth + 2")
            print(f"General geometry student journey {width}: PASS",flush=True)
        finally:page.close()

if __name__=="__main__":
    with sync_playwright() as p:
        exe=os.environ.get("V75_CHROMIUM")
        b=p.chromium.launch(headless=True,args=["--no-sandbox"],**({"executable_path":exe} if exe else {}))
        try:
            scaled_applet(b)
            run(b)
            uploaded_edition_views(b)
            if os.environ.get("V75_TEST_URL"):
                student_flow(b,os.environ["V75_TEST_URL"])
                general_student_flow(b,os.environ["V75_TEST_URL"])
        finally:b.close()
