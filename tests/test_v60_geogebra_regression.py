import unittest
from geometry_diagram_v57 import match_diagram
from geometry_geogebra_v60 import construction_options, commands, render_geogebra
from circle_tutor import _t2_check_b17

class TestV60(unittest.TestCase):
    def test_tangent_kt03(self):
        p="Cho đường tròn (O; 5 cm) và điểm A nằm ngoài đường tròn sao cho OA = 13 cm. Qua A kẻ tiếp tuyến AB với đường tròn (O), trong đó B là tiếp điểm. Tính độ dài AB."
        spec=next(iter(construction_options(p).values()))
        self.assertEqual(spec, {"kind":"tangent","R":5,"d":13})
        self.assertIn("s=Segment(A,B)",commands(spec))
        self.assertIn("deployggb.js", render_geogebra(spec))
        self.assertNotIn(p, render_geogebra(spec))
    def test_sector_kt06(self):
        p="Cho đường tròn (O; 6 cm) và cung AB có số đo 120°. Tính độ dài cung AB và diện tích hình quạt tròn OAB."
        spec=next(iter(construction_options(p).values()))
        self.assertEqual(spec, {"kind":"sector","R":6,"angle":120})
        self.assertIn("w=CircularSector(O,A,B)",commands(spec))
    def test_two_figures_kt04(self):
        p="Cho hai đường tròn (O; 6 cm) và (O'; 3 cm), biết OO' = 9 cm. a) Xác định vị trí tương đối của hai đường tròn. b) Tính diện tích hình vành khuyên giới hạn bởi hai đường tròn đồng tâm có bán kính lần lượt bằng bán kính của hai đường tròn đã cho."
        options=construction_options(p,match_diagram(p,["b15","b17"]))
        self.assertEqual({v["kind"] for v in options.values()},{"two_circles","annulus"})
    def test_missing_or_conflicting_data(self):
        self.assertEqual(construction_options("Cho đường tròn (O; 5 cm) và điểm A nằm ngoài đường tròn. Qua A kẻ tiếp tuyến AB, B là tiếp điểm."),{})
        self.assertEqual(construction_options("Cho đường tròn (O; 6 cm) và cung AB có số đo 120°. Cung AB có số đo 90°. Tính diện tích hình quạt."),{})
    def test_kt05_first_wrong_claim(self):
        p="Cho hai đường tròn (O; 8 cm) và (O'; 3 cm), biết OO' = 5 cm. Xác định vị trí tương đối của hai đường tròn."
        step="Em tính được R − r = 8 − 3 = 5 cm. Vì OO' = R − r nên em kết luận hai đường tròn tiếp xúc ngoài. Em làm đúng chưa ạ?"
        reply=_t2_check_b17(p,step)
        self.assertIsNotNone(reply)
        self.assertIn("chưa phù hợp",reply)
        self.assertNotIn("là: Tiếp xúc trong",reply)

    def test_graphics_view_and_equal_scale_guard(self):
        from geometry_geogebra_v60 import drawing_bounds
        spec={"kind":"tangent","R":5,"d":13}
        self.assertEqual(drawing_bounds(spec),[-5,13,-5,5])
        html=render_geogebra(spec)
        self.assertIn("perspective:'G'",html)
        self.assertIn("getViewProperties(1)",html)
        self.assertIn("Math.abs(sx/sy-1)<0.02",html)
        self.assertIn("Đưa hình về đúng tỉ lệ",html)
        self.assertEqual(drawing_bounds({"kind":"two_circles","R":3,"r":8,"d":1}),[-7,9,-8,8])

    def test_given_labels_ggb02_and_ggb01(self):
        from geometry_geogebra_v60 import given_annotations, given_summary
        spec={"kind":"sector","R":6,"angle":120}
        labels=given_annotations(spec)
        self.assertTrue(any('Text("6 cm"' in cmd for cmd in labels))
        self.assertTrue(any('Text("120°"' in cmd for cmd in labels))
        self.assertIn("a1=CircularArc(O,A,B)",labels)
        self.assertNotIn("4π",given_summary(spec))
        self.assertNotIn("12π",given_summary(spec))
        html=render_geogebra(spec)
        self.assertIn('id="givens"',html)
        self.assertIn("annotationsOK",html)
        self.assertNotIn("ANNOTATIONS",html)
        self.assertNotIn("GIVENS",html)
        tangent={"kind":"tangent","R":5,"d":13}
        self.assertIn("OA = 13 cm",given_summary(tangent))
        self.assertTrue(any("R = 5 cm" in cmd for cmd in given_annotations(tangent)))
        self.assertNotIn("AB = 12",given_summary(tangent))

    def test_ggb03_annulus_only_one_center(self):
        from geometry_geogebra_v60 import given_annotations, given_summary
        p="Cho hai đường tròn đồng tâm O có bán kính lần lượt là 6 cm và 3 cm. Tính diện tích hình vành khuyên tạo bởi hai đường tròn đó."
        options=construction_options(p,match_diagram(p,["b15"]))
        self.assertEqual(list(options.values()),[{"kind":"annulus","R":6,"r":3}])
        spec=next(iter(options.values()))
        self.assertNotIn("P=", " ".join(commands(spec)))
        self.assertIn("e=Circle(O,3)",commands(spec))
        self.assertIn("f=Circle(O,3)",commands(spec))
        self.assertTrue(any('Text("6 cm"' in cmd for cmd in given_annotations(spec)))
        self.assertTrue(any('Text("3 cm"' in cmd for cmd in given_annotations(spec)))
        self.assertNotIn("27",given_summary(spec))
        self.assertIn("api.setFilling('e',1)",render_geogebra(spec))

    def test_ggb03_renderer_exclusion(self):
        import ast
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/"streamlit_app.py").read_text(encoding="utf-8")
        tree=ast.parse(source)
        legacy=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="render_diagram"]
        self.assertTrue(legacy)
        guarded=[node for node in ast.walk(tree) if isinstance(node,ast.If) and isinstance(node.test,ast.UnaryOp) and isinstance(node.test.op,ast.Not) and isinstance(node.test.operand,ast.Name) and node.test.operand.id=="ggb_enabled"]
        self.assertTrue(any(call in list(ast.walk(block)) for block in guarded for call in legacy))

    def test_ggb04_center_segment_and_given_radii(self):
        from geometry_geogebra_v60 import given_annotations
        for R,r,d in [(6,4,7),(6,3,9),(8,3,5),(6,3,12),(8,3,2)]:
            with self.subTest(R=R,r=r,d=d):
                spec={"kind":"two_circles","R":R,"r":r,"d":d}
                labels=given_annotations(spec)
                self.assertIn("q3=Segment(O,P)",labels)
                for name,value in [("t1",R),("t2",r),("t3",d)]:
                    self.assertTrue(any(cmd.startswith(f'{name}=Text("{value} cm"') for cmd in labels))
                self.assertIn("api.setLineStyle(name,1)",render_geogebra(spec))
        concentric={"kind":"two_circles","R":6,"r":3,"d":0}
        self.assertNotIn("q3=Segment(O,P)",given_annotations(concentric))

    def test_ggb05_focus_and_review(self):
        from circle_tutor import ask_tutor, v60_linked_parts, v60_active_part, v60_annulus_review
        p="Cho hai đường tròn (O; 6 cm) và (O'; 3 cm), biết OO' = 9 cm. a) Xác định vị trí tương đối của hai đường tròn. b) Tính diện tích hình vành khuyên giới hạn bởi hai đường tròn đồng tâm có bán kính lần lượt bằng bán kính của hai đường tròn đã cho."
        specs=v60_linked_parts(p)
        self.assertEqual(set(specs),{"two_circles","annulus"})
        self.assertEqual(v60_active_part("Em xong câu a rồi. Giờ làm câu b.", "a"),"b")
        self.assertEqual(v60_active_part("Em tính thế này đúng chưa?", "b"),"b")
        messages=[]
        model={}
        steps=[
            ("Em làm câu a trước. Hai đường tròn ở vị trí nào?","a","b17"),
            ("Em xong câu a rồi. Giờ làm câu b: tính diện tích hình vành khuyên.","b","b15"),
            ("Em trình bày lời giải câu b như sau: S = π·6² − π·3² = 27π cm². Em làm đúng chưa?","b","b15"),
        ]
        for i,(step,part,lesson) in enumerate(steps,1):
            messages.append({"role":"student","text":step})
            reply,source,meta=ask_tutor(p,step,"b15",messages,i,False,learner_model=model)
            self.assertEqual(meta["v60_active_part"],part)
            self.assertEqual(meta["lesson"],lesson)
            self.assertFalse(meta["lesson_completed"])
            self.assertFalse(meta["session_closed"])
            self.assertEqual(meta["v60_focus_changed"],i<3)
            if part=="a":
                self.assertNotIn("diện tích",reply.lower())
            if i==3:
                self.assertIn("đều đúng",reply)
                self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
            messages.append({"role":"assistant","text":reply})
            model=meta["learning"]
        self.assertIn("chưa đúng",v60_annulus_review("S=π·6²−π·3²=26π cm².",specs["annulus"]))
        self.assertIn("sửa đơn vị",v60_annulus_review("S=π·6²−π·3²=27π cm.",specs["annulus"]))
        self.assertIsNone(v60_annulus_review("Em đoán 27π.",specs["annulus"]))

    def test_ggb05_ai_transition_no_false_completion(self):
        from unittest.mock import patch
        from circle_tutor import ask_tutor, v60_external_transition_review
        p="Cho hai đường tròn (O; 6 cm) và (O'; 3 cm), biết OO' = 9 cm. a) Xác định vị trí tương đối của hai đường tròn. b) Tính diện tích hình vành khuyên giới hạn bởi hai đường tròn đồng tâm có bán kính lần lượt bằng bán kính của hai đường tròn đã cho."
        step="Em xác định được R = 6 cm, r = 3 cm và OO' = 9 cm. Em tính được R + r = 9 cm. Vì OO' = R + r nên hai đường tròn tiếp xúc ngoài. Thầy kiểm tra lập luận của em và hướng dẫn em làm tiếp câu b với ạ."
        history=[{"role":"student","text":"Em chưa biết làm câu a."},{"role":"assistant","text":"Em hãy xác định hai bán kính."},{"role":"student","text":step}]
        with patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("No AI call allowed on deterministic transition")) as ai:
            reply,source,meta=ask_tutor(p,step,"b17",history,2,True,learner_model={"v60_active_part":"a","pedagogy_state":{"stage":"concluded","conclusion_verified":True}})
            ai.assert_not_called()
        self.assertIn("lập luận của em đúng",reply)
        self.assertIn("hiệu diện tích",reply)
        self.assertEqual(meta["v60_active_part"],"b")
        self.assertTrue(meta["v60_focus_changed"])
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertFalse(meta["ai_used"])
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"],"exploring")
        self.assertFalse(meta["learning"]["pedagogy_state"]["conclusion_verified"])
        spec={"R":6,"r":3,"d":9}
        self.assertIn("kiểm tra lại phép tính",v60_external_transition_review(step.replace("R + r = 9","R + r = 8"),spec))
        self.assertIn("chưa đủ căn cứ",v60_external_transition_review("Em xong câu a rồi, làm câu b.",spec))
        self.assertIn("kiểm tra lại bán kính",v60_external_transition_review(step.replace("R = 6","R = 5"),spec))

    def test_ggb08_symbolic_common_diagram(self):
        from geometry_geogebra_v60 import parse_double_tangent_problem, given_summary, given_annotations, drawing_bounds
        p="Cho đường tròn (O; R) và điểm M nằm ngoài đường tròn. Từ M kẻ hai tiếp tuyến MA, MB với đường tròn (O), trong đó A và B là các tiếp điểm. Gọi H là giao điểm của OM và AB. a) Chứng minh MA = MB. b) Chứng minh OM vuông góc với AB tại H. c) Chứng minh OH·OM = R². d) Kẻ đường kính AC của đường tròn (O). Chứng minh BC song song với OM."
        spec=parse_double_tangent_problem(p)
        self.assertIsNotNone(spec)
        self.assertEqual(spec["parts"],list("abcd"))
        self.assertEqual(spec["points"],["O","M","A","B","H","C"])
        self.assertEqual(list(construction_options(p).values()),[spec])
        cmds=commands(spec)
        for expected in ["c=Circle(O,4)","M=(8,0)","A=(2,2*sqrt(3))","B=(2,-2*sqrt(3))","s=Segment(M,A)","u=Segment(M,B)","v=Segment(O,M)","w=Segment(A,B)","H=(2,0)","C=(-2,-2*sqrt(3))","j=Segment(A,C)","k=Segment(B,C)"]:
            self.assertIn(expected,cmds)
        self.assertEqual(drawing_bounds(spec),[-4,8,-4,4])
        self.assertEqual(given_annotations(spec),[])
        self.assertIn("chưa cho số đo",given_summary(spec))
        self.assertNotIn("cm",given_summary(spec))
        self.assertIn("Hình minh họa",given_summary(spec))
        self.assertNotIn(p,render_geogebra(spec))
        base=parse_double_tangent_problem(p.split(" d)")[0])
        self.assertIsNotNone(base)
        self.assertEqual(commands(base),cmds[:-3])
        self.assertIsNone(parse_double_tangent_problem(p.replace("nằm ngoài","nằm trong")))
        self.assertIsNone(parse_double_tangent_problem(p.replace("H là giao điểm của OM và AB","H là giao điểm của MA và MB")))
        self.assertIsNone(parse_double_tangent_problem(p.replace("MA = MB","MA = 2MB")))
        self.assertIsNone(parse_double_tangent_problem(p.replace("Gọi H","Biết OM = R. Gọi H")))
        self.assertIsNone(parse_double_tangent_problem(p+" e) Chứng minh một kết luận khác."))
        with self.assertRaises(ValueError):
            commands({**spec,"d":3})

    def test_ggb082_parametric_double_tangent(self):
        from geometry_geogebra_v60 import given_summary, given_annotations, drawing_bounds, parse_parametric_double_tangent, _parametric_points
        import math
        p="Cho đường tròn (O; 5 cm) và điểm P nằm ngoài đường tròn sao cho OP = 13 cm. Từ P kẻ hai tiếp tuyến PA, PB với đường tròn (O), A và B là các tiếp điểm. Gọi I là giao điểm của OP và AB. a) Tính độ dài PA và PB. b) Chứng minh OP vuông góc với AB tại I. c) Tính độ dài OI và AB. d) Kẻ đường kính AD của đường tròn (O). Chứng minh BD song song với OP."
        spec=next(iter(construction_options(p).values()))
        self.assertEqual(spec["kind"],"double_tangent_param")
        self.assertEqual(spec["names"],dict(o="O",m="P",a="A",b="B",h="I",c="D"))
        self.assertEqual((spec["R"],spec["d"]),(5,13))
        self.assertEqual(drawing_bounds(spec),[-5,13,-5,5])
        _,x,y=_parametric_points(spec)
        self.assertAlmostEqual(math.hypot(x,y),5)
        self.assertAlmostEqual(math.hypot(13-x,y),12)
        self.assertAlmostEqual(x*(13-x)-y*y,0)
        self.assertIn("v=Segment(O,P)",commands(spec))
        self.assertIn("j=Segment(A,D)",commands(spec))
        self.assertIn("k=Segment(B,D)",commands(spec))
        self.assertTrue(any('Text("5 cm"' in x for x in given_annotations(spec)))
        self.assertTrue(any('Text("13 cm"' in x for x in given_annotations(spec)))
        self.assertNotIn("12 cm",given_summary(spec))
        self.assertIn("kind==='two_circles' && cmds.some",render_geogebra(spec))
        variants=[
            p.replace("5 cm","6 cm").replace("13 cm","10 cm"),
            p.replace("(O;","(K;").replace("(O)","(K)").replace("OP","KP").replace("OI","KI"),
            p.replace("5 cm","R").replace(" sao cho OP = 13 cm",""),
            p.split(" d)")[0],
            p.replace("Tính độ dài PA và PB","So sánh PA và PB"),
        ]
        for variant in variants:
            with self.subTest(variant=variant):
                result=parse_parametric_double_tangent(variant)
                self.assertIsNotNone(result)
                self.assertTrue(commands(result))
        for bad in [p.replace("13 cm","4 cm"),p.replace("nằm ngoài","nằm trong"),
                    p.replace("Gọi I","Biết PA = 1 cm. Gọi I"),
                    p.replace("Kẻ đường kính AD","Kẻ đường kính AP"),
                    p.replace("Tính độ dài OI và AB","Lấy điểm X rồi tính AB")]:
            self.assertIsNone(parse_parametric_double_tangent(bad))
            self.assertEqual(construction_options(bad),{})

    def test_ggb083_structured_circle_diameter_angle(self):
        from geometry_plan_v61 import compile_plan
        from geometry_geogebra_v60 import given_annotations, drawing_bounds, given_summary
        import math
        p="Cho đường tròn (K; 6 cm). Vẽ đường kính AB của (K). Lấy C thuộc đường tròn (K). Nối AC và BC. Chứng minh một hệ thức."
        ops=[
            dict(op="circle",center="K",radius_cm=6,evidence="Cho đường tròn (K; 6 cm)"),
            dict(op="diameter",a="A",b="B",center="K",evidence="Vẽ đường kính AB của (K)"),
            dict(op="on_circle",point="C",center="K",evidence="Lấy C thuộc đường tròn (K)"),
            dict(op="segment",a="A",b="C",evidence="Nối AC và BC"),
            dict(op="segment",a="B",b="C",evidence="Nối AC và BC"),
        ]
        spec=compile_plan(p,{"status":"ok","ops":ops})
        self.assertEqual(spec["kind"],"structured")
        self.assertEqual(set(spec["points"]),set("KABC"))
        a,b,c=(spec["points"][k] for k in "ABC")
        self.assertAlmostEqual(math.dist(a,b),12)
        self.assertAlmostEqual(math.hypot(*c),6)
        self.assertAlmostEqual((a[0]-c[0])*(b[0]-c[0])+(a[1]-c[1])*(b[1]-c[1]),0)
        self.assertEqual(drawing_bounds(spec),[-6,6,-6,6])
        self.assertIn("c=Circle(K,6)",commands(spec))
        self.assertTrue(any('R = 6 cm' in x for x in given_annotations(spec)))
        self.assertIn("minh họa",given_summary(spec))
        self.assertNotIn(p,render_geogebra(spec))
        q="Cho đường tròn (O; 4 cm). Góc ở tâm AOB bằng 120°. Tính độ dài cung AB."
        angular=compile_plan(q,{"status":"ok","ops":[
            dict(op="circle",center="O",radius_cm=4,evidence="Cho đường tròn (O; 4 cm)"),
            dict(op="central_angle",center="O",a="A",b="B",degrees=120,evidence="Góc ở tâm AOB bằng 120°")]})
        a,b=angular["points"]["A"],angular["points"]["B"]
        self.assertAlmostEqual((a[0]*b[0]+a[1]*b[1])/16,-.5)
        self.assertTrue(any('120°' in x for x in given_annotations(angular)))
        with self.assertRaises(ValueError):
            compile_plan(p,{"status":"ok","ops":[{**ops[0],"radius_cm":7},*ops[1:]]})
        with self.assertRaises(ValueError):
            compile_plan(p,{"status":"ok","ops":[ops[0],{**ops[1],"evidence":"Chứng minh một hệ thức"}]})
        with self.assertRaises(ValueError):
            compile_plan(p,{"status":"ok","ops":[ops[0],dict(op="eval",code="anything",evidence="Vẽ đường kính AB của (K)")]})
        with self.assertRaises(ValueError):
            compile_plan(p,{"status":"ok","ops":[ops[0],{**ops[1],"b":"B;Delete(A)"}]})
        with self.assertRaises(ValueError):
            compile_plan(p,{"status":"unsupported","ops":[]})

    def test_ggb083_consent_and_review_wiring(self):
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/"streamlit_app.py").read_text(encoding="utf-8")
        self.assertIn('if not ggb_options and ss.get("use_ai") and ai_is_enabled():',source)
        self.assertIn('if verified:',source)
        self.assertIn('st.session_state[plan_key] = analyze_problem(',source)
        self.assertIn('if proposed.get("review_required", True):',source)
        self.assertIn('ggb_options[auto_name] = proposed',source)
        self.assertIn('local_spec = verified_local_geometry(problem_text)',source)
        self.assertIn('ggb_options[auto_name] = local_spec',source)
        self.assertIn('Xem chi tiết phân tích (tùy chọn)',source)
        self.assertIn('v61_ggb_opt_in',source)

    def test_ggb0831_chord_length_later_subpart(self):
        import math
        from geometry_plan_v61 import compile_plan, GeometryPlanError
        from geometry_geogebra_v60 import given_annotations
        p="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        ops=[
            dict(op="circle",center="O",radius_cm=6,evidence="Cho đường tròn (O; 6 cm)"),
            dict(op="diameter",a="A",b="B",center="O",evidence="đường kính AB"),
            dict(op="chord_length",a="B",b="C",center="O",length_cm=8,evidence="BC = 8 cm"),
            dict(op="midpoint",point="H",a="A",b="C",evidence="Gọi H là trung điểm của dây AC"),
            dict(op="segment",a="O",b="H",evidence="Nối AC, BC và OH"),
        ]
        plan={"status":"ok","ops":ops}
        spec=compile_plan(p,plan)
        a,b,c,h=(spec["points"][name] for name in "ABCH")
        self.assertAlmostEqual(math.dist(b,c),8)
        self.assertAlmostEqual(math.hypot(*c),6)
        self.assertAlmostEqual(math.hypot(*h),4)
        self.assertAlmostEqual(math.dist(a,b),12)
        self.assertTrue(any('Text("8 cm"' in cmd for cmd in given_annotations(spec)))
        self.assertFalse(any('Text("4 cm"' in cmd for cmd in given_annotations(spec)))
        self.assertIn("8 cm",render_geogebra(spec))
        free=dict(op="on_circle",point="C",center="O",evidence="Lấy điểm C thuộc đường tròn (O)")
        with self.assertRaises(GeometryPlanError) as ctx:
            compile_plan(p,{"status":"ok","ops":[*ops[:2],free,*ops[3:]]})
        self.assertEqual(ctx.exception.code,"missing_measure")
        with self.assertRaises(GeometryPlanError) as ctx:
            compile_plan(p.replace("8 cm","13 cm"),{"status":"ok","ops":[*ops[:2],{**ops[2],"length_cm":13,"evidence":"BC = 13 cm"},*ops[3:]]})
        self.assertEqual(ctx.exception.code,"inconsistent_measure")
        with self.assertRaises(GeometryPlanError):
            compile_plan(p,{"status":"ok","ops":[*ops[:2],{**ops[2],"a":"A"},*ops[3:]]})
        with self.assertRaises(GeometryPlanError) as ctx:
            compile_plan(p,{"status":"unsupported","ops":[]})
        self.assertEqual(ctx.exception.code,"unsupported")

    def test_ggb0832_separate_goals_and_explicit_relations(self):
        import math
        from geometry_plan_v61 import split_geometry_clauses, explicit_circle_plan, compile_plan, GeometryPlanError
        p="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        givens,goals=split_geometry_clauses(p)
        self.assertEqual(len(goals),3)
        self.assertIn("BC = 8 cm.",givens)
        self.assertTrue(all("Chứng minh" not in g for g in givens))
        plan=explicit_circle_plan(p)
        self.assertIn("chord_length",[item["op"] for item in plan["ops"]])
        self.assertNotIn("on_circle",[item["op"] for item in plan["ops"]])
        spec=compile_plan(p,plan)
        self.assertAlmostEqual(math.dist(spec["points"]["B"],spec["points"]["C"]),8)
        self.assertAlmostEqual(math.dist(spec["points"]["O"],spec["points"]["H"]),4)
        q="Cho đường tròn (K; 5 cm) có đường kính MN. Lấy điểm P thuộc đường tròn (K), khác M và N. Gọi I là trung điểm của dây MP. Nối MP, NP và KI. a) Chứng minh KI song song với NP. b) Tính độ dài KI, biết NP = 6 cm."
        other=compile_plan(q,explicit_circle_plan(q))
        self.assertAlmostEqual(math.dist(other["points"]["N"],other["points"]["P"]),6)
        self.assertAlmostEqual(math.dist(other["points"]["K"],other["points"]["I"]),3)
        for bad in [p.replace("8 cm","13 cm"),p.replace("Nối AC, BC và OH.","Nối AC, BC và OH. Vẽ tiếp tuyến tại C."),p.replace("BC = 8 cm","OH = 8 cm"),p.replace("Chứng minh OH song song với BC","Cho OH song song với BC")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                compile_plan(bad,explicit_circle_plan(bad))

    def test_ggb0833_automatic_local_review_gate(self):
        from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
        from geometry_geogebra_v60 import given_annotations
        import math
        p="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        spec=verified_local_geometry(p)
        self.assertIs(spec["review_required"],False)
        self.assertEqual(spec["analysis_source"],"Quy tắc hình học")
        self.assertAlmostEqual(math.dist(spec["points"]["B"],spec["points"]["C"]),8)
        self.assertTrue(any('8 cm' in x for x in given_annotations(spec)))
        for bad in [p.replace("8 cm","13 cm"),
                    p.replace("Chứng minh OH song song với BC","Chứng minh OH song song với BC trong trường hợp C là trung điểm cung AB"),
                    p.replace("Nối AC, BC và OH.","Nối AC, BC và OH. Kẻ tiếp tuyến tại C."),
                    p.replace("BC = 8 cm","OH = 8 cm")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                verified_local_geometry(bad)

    def test_ggb0834_layout_measurement_geometry(self):
        import math
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry
        p="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        spec=verified_local_geometry(p)
        layout=measurement_layout_geometry(spec)
        self.assertEqual(len(layout["points"]),5)
        self.assertEqual({m["description"] for m in layout["measurements"]},{"R = 6 cm","BC = 8 cm"})
        self.assertAlmostEqual(math.hypot(*layout["measurements"][0]["anchor"]),3)
        self.assertGreaterEqual(len(layout["lines"]),132)
        html=render_geogebra(spec)
        self.assertIn('id="givens" hidden',html)
        self.assertIn("layoutMeasurementLabels(items,obstacles,w,h)",html)
        self.assertIn("overflow.hidden=true",html)
        self.assertIn("BC = 8 cm",html)
        self.assertNotIn("t1=Text(",html)
        self.assertNotIn("t2=Text(",html)
        self.assertNotIn("LAYOUTDATA",html)
        self.assertNotIn("LAYOUTSCRIPT",html)
        for sample in [
            {"kind":"tangent","R":5,"d":13},
            {"kind":"sector","R":6,"angle":120},
            {"kind":"two_circles","R":6,"r":3,"d":7},
            {"kind":"annulus","R":6,"r":3},
        ]:
            geometry=measurement_layout_geometry(sample)
            self.assertTrue(geometry["measurements"])
            self.assertTrue(geometry["lines"])

    def test_ggb0834_screen_space_no_overlap(self):
        import json, shutil, subprocess
        from pathlib import Path
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry
        node=shutil.which("node")
        if not node:
            self.skipTest("Node.js not available for JavaScript layout regression")
        path=Path(__file__).resolve().parents[1]/"geometry_label_layout_v61.js"
        p="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        geometry=measurement_layout_geometry(verified_local_geometry(p))
        js=r"""
const assert=require('node:assert/strict');
const {layoutMeasurementLabels}=require(process.argv[1]);
const geometry=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const width of [220,340,600]){
 const height=300,scale=Math.max(12/width,12/height)*1.28;
 const project=([x,y])=>[width/2+x/scale,height/2-y/scale];
 const obstacles={points:geometry.points.map(project),lines:geometry.lines.map(l=>l.map(project))};
 const items=geometry.measurements.map(m=>({anchor:project(m.anchor),w:m.text.length*8+2,h:20}));
 const placed=layoutMeasurementLabels(items,obstacles,width,height);
 assert.equal(placed.length,2);
 if(width>=340) assert.ok(placed.every(Boolean),'normal width must fit both measures');
 for(const p of placed.filter(Boolean)){
   assert.ok(p.x>=5&&p.y>=5&&p.x+p.w<=width-5&&p.y+p.h<=height-5);
   for(const [x,y] of obstacles.points){
     assert.ok(p.x+p.w+3<=x-21||p.x-3>=x+28||p.y+p.h+3<=y-24||p.y-3>=y+21);
   }
   // Densely sample every actual line to independently check clearance.
   for(const [a,b] of obstacles.lines){
     for(let i=0;i<=80;i++){
       const x=a[0]+(b[0]-a[0])*i/80,y=a[1]+(b[1]-a[1])*i/80;
       assert.ok(!(x>p.x-2&&x<p.x+p.w+2&&y>p.y-2&&y<p.y+p.h+2));
     }
   }
 }
 if(placed.every(Boolean)){
   const [a,b]=placed;
   assert.ok(a.x+a.w<=b.x||b.x+b.w<=a.x||a.y+a.h<=b.y||b.y+b.h<=a.y);
 }
}
assert.deepEqual(layoutMeasurementLabels([{anchor:[10,10],w:80,h:20}],{points:[],lines:[]},40,30),[null]);
"""
        subprocess.run([node,"-e",js,str(path)],input=json.dumps(geometry),text=True,check=True,capture_output=True)
        # Also parse the actual inline browser program, not only the pure helper.
        import re
        html=render_geogebra(verified_local_geometry(p))
        inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
        subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)

    def test_ggb0841_chord_offset_and_perpendicular_foot(self):
        import math
        from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
        from geometry_geogebra_v60 import measurement_layout_geometry
        p="Cho đường tròn (O; 5 cm). Vẽ dây AB. Kẻ OH vuông góc với AB tại H, biết OH = 3 cm. a) Chứng minh HA = HB. b) Tính AB."
        spec=verified_local_geometry(p)
        self.assertIs(spec["review_required"],False)
        o,a,b,h=(spec["points"][k] for k in "OABH")
        self.assertAlmostEqual(math.dist(o,h),3)
        self.assertAlmostEqual(math.dist(a,b),8)
        self.assertAlmostEqual(math.dist(o,a),5)
        self.assertAlmostEqual(math.dist(o,b),5)
        self.assertAlmostEqual(math.dist(a,h),math.dist(b,h))
        self.assertAlmostEqual(sum((h[i]-o[i])*(b[i]-a[i]) for i in range(2)),0)
        layout=measurement_layout_geometry(spec)
        self.assertEqual({m["description"] for m in layout["measurements"]},{"R = 5 cm","OH = 3 cm"})
        self.assertNotIn("8 cm",[m["text"] for m in layout["measurements"]])
        self.assertIn("layoutMeasurementLabels",render_geogebra(spec))
        q="Cho đường tròn (K; 13 cm). Vẽ dây CD. Biết CD = 10 cm. Kẻ KI vuông góc với CD tại I. Tính KI."
        other=verified_local_geometry(q)
        self.assertAlmostEqual(math.dist(other["points"]["K"],other["points"]["I"]),12)
        self.assertEqual({m["description"] for m in measurement_layout_geometry(other)["measurements"]},{"R = 13 cm","CD = 10 cm"})
        for bad in [p.replace("3 cm","5 cm"),p.replace("3 cm","6 cm"),p.replace("OH = 3 cm","OH = 0 cm"),p.replace("Vẽ dây AB.","Vẽ dây AB. Vẽ tiếp tuyến tại A."),p.replace("tại H","tại M"),p.replace("biết OH","biết OA")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                verified_local_geometry(bad)

    def test_ggb0842_decimal_coordinates_and_given_right_angle(self):
        import math, re
        from geometry_plan_v61 import verified_local_geometry, structured_commands
        from geometry_geogebra_v60 import measurement_layout_geometry
        p="Cho đường tròn (O; 5 cm). Vẽ dây AB. Kẻ OH vuông góc với AB tại H, biết OH = 3 cm. a) Chứng minh HA = HB. b) Tính AB."
        spec=verified_local_geometry(p)
        self.assertEqual(spec["points"]["H"],(0.,3.))
        self.assertEqual(spec["right_angles"],[("O","H","A")])
        cmds=structured_commands(spec)
        self.assertIn("H=(0,3)",cmds)
        self.assertIn("A=(-4,3)",cmds)
        self.assertIn("B=(4,3)",cmds)
        self.assertEqual([c for c in cmds if "=Segment(" in c],["s1=Segment(A,B)","s2=Segment(O,H)","s3=Segment(O,A)"])
        # Scientific notation must not enter any numeric point expression,
        # even for a residual from a different trigonometric construction.
        tiny={**spec,"points":{**spec["points"],"H":(1.836970198721e-16,3.)}}
        for cmd in structured_commands(tiny):
            self.assertNotRegex(cmd,r"\d[eE][+-]\d")
        geometry=measurement_layout_geometry(spec)
        self.assertEqual(len(geometry["right_markers"]),1)
        m0,m1,m2=geometry["right_markers"][0]
        self.assertAlmostEqual(sum((m0[i]-m1[i])*(m2[i]-m1[i]) for i in range(2)),0)
        self.assertEqual(geometry["named_points"]["H"],(0.,3.))
        html=render_geogebra(spec)
        self.assertIn("api.getXcoord(name)",html)
        self.assertIn("api.getYcoord(name)",html)
        self.assertIn("point coordinate mismatch",html)
        self.assertIn("segment mismatch",html)
        self.assertIn("layoutData.right_markers",html)
        self.assertIn("H=(0,3)",html)
        self.assertNotIn("8 cm",[m["text"] for m in geometry["measurements"]])
        q="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        self.assertEqual(measurement_layout_geometry(verified_local_geometry(q))["right_markers"],[])
        import shutil, subprocess
        node=shutil.which("node")
        if node:
            inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
            subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)

    def test_ggb0843_segment_attached_labels(self):
        import json, math, shutil, subprocess
        from pathlib import Path
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry
        p="Cho đường tròn (O; 5 cm). Vẽ dây AB. Kẻ OH vuông góc với AB tại H, biết OH = 3 cm. a) Chứng minh HA = HB. b) Tính AB."
        q="Cho đường tròn (K; 13 cm). Vẽ dây CD. Biết CD = 10 cm. Kẻ KI vuông góc với CD tại I. Tính KI."
        geometries=[]
        for problem,center,end,foot in [(p,"O","A","H"),(q,"K","C","I")]:
            spec=verified_local_geometry(problem)
            pts=spec["points"]
            self.assertIn((center,end),spec["segments"])
            self.assertAlmostEqual(math.dist(pts[center],pts[end]),spec["R"])
            geo=measurement_layout_geometry(spec)
            self.assertEqual(geo["measurements"][0]["attachment"],[pts[center],pts[end]])
            self.assertEqual(len(geo["right_markers"]),1)
            self.assertTrue(all(m["attachment"] for m in geo["measurements"]))
            self.assertIn("item.attachment.map(project)",render_geogebra(spec))
            geometries.append(geo)
        self.assertEqual(geometries[0]["measurements"][1]["attachment"],[(0.,0.),(0.,3.)])
        node=shutil.which("node")
        if not node:
            self.skipTest("Node.js not available")
        js=r"""
const assert=require('node:assert/strict');
const {layoutMeasurementLabels}=require(process.argv[1]);
const geometries=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const geo of geometries){
 for(const width of [220,360,600]){
  const height=300;
  const R=Math.max(...geo.points.map(p=>Math.hypot(...p)));
  const scale=Math.max(2*R/width,2*R/height)*1.28;
  const project=([x,y])=>[width/2+x/scale,height/2-y/scale];
  const obstacles={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
  const items=geo.measurements.map(m=>({anchor:project(m.anchor),attachment:m.attachment.map(project),w:m.text.length*7.5+2,h:20}));
  const placed=layoutMeasurementLabels(items,obstacles,width,height);
  if(geo===geometries[0]&&width>=360)assert.ok(placed.every(Boolean),'ordinary 3-4-5 chord must display both labels');
  for(let i=0;i<placed.length;i++){
   const r=placed[i];
   if(!r)continue;
   const [a,b]=items[i].attachment,dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy);
   const nx=-dy/L,ny=dx/L,cx=r.x+r.w/2,cy=r.y+r.h/2;
   const gap=Math.abs((cx-a[0])*nx+(cy-a[1])*ny)-Math.abs(nx)*r.w/2-Math.abs(ny)*r.h/2;
   assert.ok(gap>=5.99&&gap<=18.01,'label detached from segment');
   const t=((cx-a[0])*dx+(cy-a[1])*dy)/(L*L);
   assert.ok(t>=.179&&t<=.821);
   for(const [x,y] of obstacles.points){
    assert.ok(r.x+r.w+3<=x-10||r.x-3>=x+28||r.y+r.h+3<=y-24||r.y-3>=y+10);
   }
   for(const [u,v] of obstacles.lines){
    for(let j=0;j<=80;j++){
     const x=u[0]+(v[0]-u[0])*j/80,y=u[1]+(v[1]-u[1])*j/80;
     assert.ok(!(x>r.x-2&&x<r.x+r.w+2&&y>r.y-2&&y<r.y+r.h+2));
    }
   }
  }
 }
}
"""
        path=Path(__file__).resolve().parents[1]/"geometry_label_layout_v61.js"
        subprocess.run([node,"-e",js,str(path)],input=json.dumps(geometries),text=True,check=True,capture_output=True)

    def test_ggb0844_point_labels_and_given_equality_marks(self):
        import math, json, shutil, subprocess, re
        from pathlib import Path
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry
        p="Cho đường tròn (K; 13 cm). Vẽ dây CD. Biết CD = 10 cm. Kẻ KI vuông góc với CD tại I. a) Chứng minh IC = ID. b) Tính độ dài KI."
        q="Cho đường tròn (O; 6 cm) có đường kính AB. Lấy điểm C thuộc đường tròn (O), khác A và B. Gọi H là trung điểm của dây AC. Nối AC, BC và OH. a) Chứng minh OH vuông góc với AC. b) Chứng minh OH song song với BC. c) Tính độ dài OH, biết BC = 8 cm."
        first=verified_local_geometry(p)
        pts=first["points"]
        self.assertAlmostEqual(pts["C"][1],pts["D"][1])
        self.assertAlmostEqual(pts["I"][0],0.)
        self.assertAlmostEqual(math.dist(pts["K"],pts["I"]),12.)
        self.assertEqual(first["equal_segments"],[])
        second=verified_local_geometry(q)
        self.assertEqual(second["equal_segments"],[(("A","H"),("H","C"))])
        g1,g2=(measurement_layout_geometry(s) for s in (first,second))
        self.assertEqual(len(g1["right_markers"]),1)
        self.assertEqual(g1["equal_markers"],[])
        self.assertEqual(g2["right_markers"],[])
        self.assertEqual(len(g2["equal_markers"]),2)
        for mark,seg in zip(g2["equal_markers"],[("A","H"),("H","C")]):
            a,b=map(second["points"].get,seg)
            u,v=mark
            self.assertAlmostEqual(sum((b[i]-a[i])*(v[i]-u[i]) for i in range(2)),0.)
            for i in range(2):
                self.assertAlmostEqual((u[i]+v[i])/2,(a[i]+b[i])/2)
        html=render_geogebra(first)
        self.assertIn("layoutPointNames(nameItems,obstacles,w,h)",html)
        self.assertIn("obstacles.nameBoxes=namePositions",html)
        node=shutil.which("node")
        if not node:
            self.skipTest("Node.js not available")
        js=r"""
const assert=require('node:assert/strict');
const {layoutPointNames,layoutMeasurementLabels}=require(process.argv[1]);
const geometries=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const geo of geometries){
 for(const width of [220,360,600]){
  const height=300,R=Math.max(...geo.points.map(p=>Math.hypot(...p)));
  const scale=Math.max(2*R/width,2*R/height)*1.28;
  const project=([x,y])=>[width/2+x/scale,height/2-y/scale];
  const obstacles={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
  const names=layoutPointNames(obstacles.points.map(point=>({point,w:13,h:20})),obstacles,width,height);
  assert.ok(names.every(Boolean),'point names must all be placed');
  for(let i=0;i<names.length;i++){
   const r=names[i];
   for(const [a,b] of obstacles.lines){
    for(let j=0;j<=80;j++){
     const x=a[0]+(b[0]-a[0])*j/80,y=a[1]+(b[1]-a[1])*j/80;
     assert.ok(!(x>r.x-1&&x<r.x+r.w+1&&y>r.y-1&&y<r.y+r.h+1),'line or angle mark crosses point label');
    }
   }
  }
  obstacles.nameBoxes=names;
  const items=geo.measurements.map(m=>({anchor:project(m.anchor),attachment:m.attachment?m.attachment.map(project):null,w:m.text.length*7.5+2,h:20}));
  const placed=layoutMeasurementLabels(items,obstacles,width,height);
  if(geo===geometries[0]&&width>=360){
   assert.ok(placed.every(Boolean),'both measured lengths must fit the ordinary 5-12-13 chord diagram');
  }
  for(const r of placed.filter(Boolean)){
   for(const [x,y] of obstacles.points)
    assert.ok(r.x+r.w+3<=x-4||r.x-3>=x+4||r.y+r.h+3<=y-4||r.y-3>=y+4);
   for(const [a,b] of obstacles.lines){
    for(let j=0;j<=80;j++){
     const x=a[0]+(b[0]-a[0])*j/80,y=a[1]+(b[1]-a[1])*j/80;
     assert.ok(!(x>r.x-2&&x<r.x+r.w+2&&y>r.y-2&&y<r.y+r.h+2));
    }
   }
   for(const n of names)assert.ok(r.x+r.w<=n.x||n.x+n.w<=r.x||r.y+r.h<=n.y||n.y+n.h<=r.y);
  }
 }
}
"""
        path=Path(__file__).resolve().parents[1]/"geometry_label_layout_v61.js"
        subprocess.run([node,"-e",js,str(path)],input=json.dumps([g1,g2]),text=True,check=True,capture_output=True)
        inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
        subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)

    def test_ggb0851_named_tangent_constructions(self):
        import math
        from geometry_plan_v61 import verified_local_geometry, GeometryPlanError, structured_commands
        from geometry_geogebra_v60 import measurement_layout_geometry, construction_options
        p="Cho đường tròn (K; 5 cm). Lấy điểm P nằm ngoài đường tròn (K) sao cho KP = 13 cm. Từ P kẻ tiếp tuyến PT với đường tròn (K) tại T. a) Chứng minh KT vuông góc với PT. b) Tính PT."
        q="Cho đường tròn (N; 6 cm). Lấy điểm M nằm ngoài đường tròn (N) sao cho NM = 10 cm. Từ M kẻ hai tiếp tuyến MC, MD với đường tròn (N), C và D là các tiếp điểm. Nối CD. a) Chứng minh MC = MD. b) Tính MC."
        for problem,center,outer,ends,R,d in [(p,"K","P","T",5,13),(q,"N","M","CD",6,10)]:
            self.assertFalse(construction_options(problem))
            spec=verified_local_geometry(problem)
            self.assertFalse(spec["review_required"])
            pts=spec["points"]
            self.assertEqual(set(pts),set(center+outer+ends))
            self.assertAlmostEqual(math.dist(pts[center],pts[outer]),d)
            for endpoint in ends:
                a,o,m=(pts[k] for k in (endpoint,center,outer))
                self.assertAlmostEqual(math.dist(a,o),R)
                self.assertAlmostEqual(sum((o[i]-a[i])*(m[i]-a[i]) for i in range(2)),0.)
                self.assertAlmostEqual(math.dist(a,m),math.sqrt(d*d-R*R))
                self.assertIn((outer,endpoint),spec["segments"])
                self.assertIn((center,endpoint),spec["segments"])
            self.assertEqual(spec["right_angles"],[])
            self.assertEqual(spec["equal_segments"],[])
            geo=measurement_layout_geometry(spec)
            self.assertEqual({m["description"] for m in geo["measurements"]},{f"R = {R} cm",f"{center}{outer} = {d} cm"})
            self.assertTrue(all(m["attachment"] for m in geo["measurements"]))
            self.assertNotIn(f"{math.sqrt(d*d-R*R):g} cm",[m["text"] for m in geo["measurements"]])
            self.assertIn("layoutPointNames",render_geogebra(spec))
            self.assertTrue(all("e-" not in cmd for cmd in structured_commands(spec)))
        for bad in [p.replace("13 cm","4 cm"),p.replace("13 cm","5 cm"),
                    p.replace("tại T","tại Q"),
                    p.replace("Từ P kẻ","Từ Q kẻ"),
                    p.replace("a) Chứng minh","Vẽ thêm dây AB. a) Chứng minh"),
                    q.replace("C và D là các tiếp điểm","C và E là các tiếp điểm")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                verified_local_geometry(bad)

    def test_ggb0852_tangent_calculation_goals_and_safe_marks(self):
        from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
        from geometry_geogebra_v60 import measurement_layout_geometry
        base="Cho đường tròn (K; 5 cm). Lấy điểm P nằm ngoài đường tròn (K) sao cho KP = 13 cm. Từ P kẻ tiếp tuyến PT với đường tròn (K) tại T."
        p=base+" a) Tính độ dài PT. b) Tính diện tích tam giác KPT. c) Tính khoảng cách từ T đến đường thẳng KP."
        spec=verified_local_geometry(p)
        self.assertFalse(spec["review_required"])
        self.assertEqual(set(spec["points"]),set("KPT"))
        self.assertEqual(spec["right_angles"],[("K","T","P")])
        self.assertEqual(spec["equal_segments"],[])
        geo=measurement_layout_geometry(spec)
        self.assertEqual(len(geo["right_markers"]),1)
        self.assertEqual({m["description"] for m in geo["measurements"]},{"R = 5 cm","KP = 13 cm"})
        self.assertEqual(verified_local_geometry(base+" a) Chứng minh KT vuông góc với PT. b) Tính PT.")["right_angles"],[])
        q="Cho đường tròn (N; 6 cm). Lấy điểm M nằm ngoài đường tròn (N) sao cho NM = 10 cm. Từ M kẻ hai tiếp tuyến MC, MD với đường tròn (N), C và D là các tiếp điểm. Nối CD. Tính MC."
        two=verified_local_geometry(q)
        self.assertEqual(two["right_angles"],[("N","C","M"),("N","D","M")])
        self.assertEqual(two["equal_segments"],[(("M","C"),("M","D"))])
        for bad in [p.replace("tam giác KPT","tam giác KPH"),
                    p.replace("tam giác KPT","tam giác KKK"),
                    p.replace("đường thẳng KP","đường thẳng KM"),
                    p.replace("Tính diện tích tam giác KPT","Tính diện tích tam giác KPT khi có thêm đường cao TH")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                verified_local_geometry(bad)

    def test_ggb0853_crowded_double_tangent_dimensions(self):
        import json, shutil, subprocess, re
        from pathlib import Path
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry, drawing_bounds
        p="Cho đường tròn (N; 6 cm). Lấy điểm M nằm ngoài đường tròn (N) sao cho NM = 10 cm. Từ M kẻ hai tiếp tuyến MC, MD với đường tròn (N), C và D là các tiếp điểm. Nối CD. a) Tính độ dài MC và MD. b) Tính độ dài CD. c) Tính diện tích tam giác MCD."
        spec=verified_local_geometry(p)
        geo=measurement_layout_geometry(spec)
        self.assertEqual(len(geo["right_markers"]),2)
        self.assertEqual(len(geo["equal_markers"]),2)
        self.assertEqual({m["description"] for m in geo["measurements"]},{"R = 6 cm","NM = 10 cm"})
        html=render_geogebra(spec)
        self.assertIn("layoutCompactMeasurements(items,compactItems,obstacles,w,h)",html)
        self.assertIn('halo.setAttribute("stroke","white")',html)
        node=shutil.which("node")
        if not node:
            self.skipTest("Node.js not available")
        js=r"""
const assert=require('node:assert/strict');
const {layoutPointNames,layoutCompactMeasurements}=require(process.argv[1]);
const {geo,bounds}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const [xmin,xmax,ymin,ymax]=bounds;
for(const width of [220,300,344,360,400,600]){
 const height=300,scale=Math.max((xmax-xmin)/width,(ymax-ymin)/height)*1.28;
 const project=([x,y])=>[width/2+(x-(xmin+xmax)/2)/scale,height/2-(y-(ymin+ymax)/2)/scale];
 const obstacles={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
 obstacles.nameBoxes=layoutPointNames(obstacles.points.map(point=>({point,w:13,h:20})),obstacles,width,height);
 assert.ok(obstacles.nameBoxes.every(Boolean));
 const items=geo.measurements.map((m,i)=>({anchor:project(m.anchor),attachment:m.attachment.map(project),w:i===0?65:38,h:20}));
 const compact=items.map((item,i)=>({...item,w:i===0?56:33,h:17}));
 const result=layoutCompactMeasurements(items,compact,obstacles,width,height);
 if(width>=344) assert.ok(result.positions.every(Boolean),'both labels must fit at ordinary width');
 for(const [i,r] of result.positions.entries()){
   if(!r)continue;
   assert.ok(r.x>=5&&r.y>=5&&r.x+r.w<=width-5&&r.y+r.h<=height-5);
   for(const n of obstacles.nameBoxes)assert.ok(r.x+r.w<=n.x||n.x+n.w<=r.x||r.y+r.h<=n.y||n.y+n.h<=r.y);
   for(const [a,b] of obstacles.lines){
     for(let j=0;j<=80;j++){
       const x=a[0]+(b[0]-a[0])*j/80,y=a[1]+(b[1]-a[1])*j/80;
       assert.ok(!(x>r.x-2&&x<r.x+r.w+2&&y>r.y-2&&y<r.y+r.h+2));
     }
   }
   const [a,b]=items[i].attachment,dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy);
   const nx=-dy/L,ny=dx/L;
   const gap=Math.abs((r.x+r.w/2-a[0])*nx+(r.y+r.h/2-a[1])*ny)-Math.abs(nx)*r.w/2-Math.abs(ny)*r.h/2;
   assert.ok(gap>=3.99&&gap<=18.01);
 }
}
"""
        path=Path(__file__).resolve().parents[1]/"geometry_label_layout_v61.js"
        subprocess.run([node,"-e",js,str(path)],input=json.dumps({"geo":geo,"bounds":drawing_bounds(spec)}),text=True,check=True,capture_output=True)
        inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
        subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)

    def test_ggb0855_tight_direct_dimension_without_leader(self):
        import json, shutil, subprocess, re
        from pathlib import Path
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry, drawing_bounds
        p="Cho đường tròn (N; 6 cm). Lấy điểm M nằm ngoài đường tròn (N) sao cho NM = 10 cm. Từ M kẻ hai tiếp tuyến MC, MD với đường tròn (N), C và D là các tiếp điểm. Nối CD. a) Tính độ dài MC và MD. b) Tính độ dài CD. c) Tính diện tích tam giác MCD."
        spec=verified_local_geometry(p)
        geo=measurement_layout_geometry(spec)
        html=render_geogebra(spec)
        self.assertIn("layoutTightMeasurements(tightItems,positions,obstacles,w,h)",html)
        self.assertNotIn('line.setAttribute("stroke-dasharray","3 3")',html)
        self.assertEqual(len(geo["equal_markers"]),2)
        self.assertEqual(len(geo["right_markers"]),2)
        node=shutil.which("node")
        if not node:
            self.skipTest("Node.js not available")
        js=r"""
const assert=require('node:assert/strict');
const {layoutPointNames,layoutMeasurementLabels,layoutTightMeasurements}=require(process.argv[1]);
const {geo,bounds}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const [xmin,xmax,ymin,ymax]=bounds;
for(const width of [300,344,360,400,600]){
 const height=300,scale=Math.max((xmax-xmin)/width,(ymax-ymin)/height)*1.28;
 const project=([x,y])=>[width/2+(x-(xmin+xmax)/2)/scale,height/2-(y-(ymin+ymax)/2)/scale];
 const obstacles={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
 obstacles.nameBoxes=layoutPointNames(obstacles.points.map(point=>({point,w:14,h:20})),obstacles,width,height);
 assert.ok(obstacles.nameBoxes.every(Boolean));
 const items=geo.measurements.map((m,i)=>({anchor:project(m.anchor),attachment:m.attachment.map(project),w:i===0?65:44,h:20}));
 const initial=layoutMeasurementLabels(items,obstacles,width,height);
 // Force the tight fallback for the center distance to test the exact
 // target region, rather than allow a successful earlier pass to mask it.
 initial[1]=null;
 const tight=items.map((item,i)=>({...item,w:i===0?59:39,h:15}));
 const result=layoutTightMeasurements(tight,initial,obstacles,width,height);
 if(width>=344)assert.ok(result.every(Boolean),'both labels visible at normal width');
 for(const [i,r] of result.entries()){
   if(!r)continue;
   assert.ok(!r.leader,'no leader in the diagram');
   if(initial[i])assert.deepEqual(r,initial[i]);
   assert.ok(r.x>=5&&r.y>=5&&r.x+r.w<=width-5&&r.y+r.h<=height-5);
   for(const n of obstacles.nameBoxes)assert.ok(r.x+r.w<=n.x||n.x+n.w<=r.x||r.y+r.h<=n.y||n.y+n.h<=r.y);
   for(const [a,b] of obstacles.lines)for(let j=0;j<=80;j++){
     const x=a[0]+(b[0]-a[0])*j/80,y=a[1]+(b[1]-a[1])*j/80;
     assert.ok(!(x>r.x-1.9&&x<r.x+r.w+1.9&&y>r.y-1.9&&y<r.y+r.h+1.9));
   }
   if(i===1&&width>=344){
     const [nx,ny]=project(geo.named_points.N), [cdx]=project(geo.named_points.C);
     assert.ok(r.x>nx&&r.x+r.w<cdx,'label must lie between N and CD');
     assert.ok(r.y>ny&&r.y-ny<=18,'label just below NM');
   }
 }
}
"""
        path=Path(__file__).resolve().parents[1]/"geometry_label_layout_v61.js"
        subprocess.run([node,"-e",js,str(path)],input=json.dumps({"geo":geo,"bounds":drawing_bounds(spec)}),text=True,check=True,capture_output=True)
        inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
        subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)

    def test_ggb0861_named_minor_arc_and_sector(self):
        import math, re, shutil, subprocess
        from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
        from geometry_geogebra_v60 import measurement_layout_geometry, construction_options
        p="Cho đường tròn (K; 9 cm). Lấy hai điểm A và B thuộc đường tròn (K) sao cho góc AKB bằng 100°. a) Tính độ dài cung nhỏ AB. b) Tính diện tích hình quạt tròn KAB."
        q="Cho đường tròn (I; 6 cm). Cung nhỏ CD có số đo 135°. a) Tính độ dài cung nhỏ CD. b) Tính diện tích hình quạt tròn ICD."
        for problem,o,a,b,R,deg in [(p,"K","A","B",9,100),(q,"I","C","D",6,135)]:
            self.assertFalse(construction_options(problem))
            spec=verified_local_geometry(problem)
            self.assertFalse(spec["review_required"])
            self.assertEqual(set(spec["points"]),{o,a,b})
            A,B=spec["points"][a],spec["points"][b]
            self.assertAlmostEqual(math.hypot(*A),R)
            self.assertAlmostEqual(math.hypot(*B),R)
            self.assertAlmostEqual(sum(x*y for x,y in zip(A,B))/R**2,math.cos(math.radians(deg)))
            self.assertEqual(spec["central_angles"],[(a,o,b,deg)])
            self.assertEqual(spec["sector_highlights"],[(a,o,b,deg)])
            geo=measurement_layout_geometry(spec)
            self.assertEqual(len(geo["angle_markers"]),1)
            self.assertEqual(len(geo["sector_polygons"]),1)
            self.assertEqual(len(geo["arc_highlights"]),1)
            for i in range(2):
                self.assertAlmostEqual(geo["arc_highlights"][0][0][i],A[i])
                self.assertAlmostEqual(geo["arc_highlights"][0][-1][i],B[i])
            self.assertEqual({m["text"] for m in geo["measurements"]},{f"R = {R} cm",f"{deg}°"})
            self.assertTrue(geo["measurements"][0]["attachment"])
            html=render_geogebra(spec)
            self.assertIn("layoutData.sector_polygons",html)
            self.assertIn("layoutData.angle_markers",html)
            node=shutil.which("node")
            if node:
                inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
                subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)
        for bad in [p.replace("100°","200°"),p.replace("100°","180°"),
                    p.replace("góc AKB","góc AHB"),
                    p.replace("cung nhỏ AB","cung lớn AB"),
                    p.replace("KAB.","KAC."),p.replace("KAB.","AKB."),
                    p.replace("a) Tính","Vẽ thêm dây BC. a) Tính"),
                    p.replace("góc AKB bằng 100°","góc AKB bằng 100° và AB = 5 cm")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                verified_local_geometry(bad)

    def test_ggb0862_explicit_major_arc_and_sector(self):
        import math, re, shutil, subprocess
        from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
        from geometry_geogebra_v60 import measurement_layout_geometry, construction_options
        p="Cho đường tròn (H; 8 cm). Cung lớn MN có số đo 240°. a) Tính độ dài cung lớn MN. b) Tính diện tích hình quạt tròn ứng với cung lớn MN."
        q="Cho đường tròn (K; 5 cm). Cung lớn AB có số đo 270°. a) Tính độ dài cung lớn AB. b) Tính diện tích hình quạt tròn ứng với cung lớn AB."
        for problem,o,a,b,R,deg in [(p,"H","M","N",8,240),(q,"K","A","B",5,270)]:
            self.assertFalse(construction_options(problem))
            spec=verified_local_geometry(problem)
            self.assertFalse(spec["review_required"])
            self.assertEqual(spec["central_angles"],[])
            self.assertEqual(spec["major_arcs"],[(a,o,b,deg)])
            self.assertEqual(spec["sector_highlights"],[(a,o,b,deg)])
            A,B=spec["points"][a],spec["points"][b]
            self.assertAlmostEqual(math.hypot(*A),R)
            self.assertAlmostEqual(math.hypot(*B),R)
            self.assertAlmostEqual(sum(x*y for x,y in zip(A,B))/R**2,math.cos(math.radians(deg)))
            geo=measurement_layout_geometry(spec)
            self.assertEqual(geo["angle_markers"],[])
            self.assertEqual(len(geo["sweep_markers"]),1)
            marker=geo["sweep_markers"][0]
            self.assertEqual(len(marker),129)
            for xy in marker:
                self.assertAlmostEqual(math.hypot(*xy),.19*R)
            for i in range(2):
                self.assertAlmostEqual(marker[0][i],.19*A[i])
                self.assertAlmostEqual(marker[-1][i],.19*B[i])
            self.assertAlmostEqual(sum(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1]) for u,v in zip(marker,marker[1:])),math.radians(deg))
            self.assertEqual(len(geo["arc_highlights"]),1)
            arc=geo["arc_highlights"][0]
            self.assertEqual(len(arc),129)
            self.assertEqual(len(geo["sector_polygons"]),1)
            for i in range(2):
                self.assertAlmostEqual(arc[0][i],A[i])
                self.assertAlmostEqual(arc[-1][i],B[i])
            self.assertAlmostEqual(sum(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1]) for u,v in zip(arc,arc[1:])),math.radians(deg))
            poly=geo["sector_polygons"][0]
            area=abs(sum(u[0]*v[1]-u[1]*v[0] for u,v in zip(poly,poly[1:]+poly[:1])))/2
            self.assertAlmostEqual(area/(math.pi*R*R),deg/360,delta=.0002)
            self.assertEqual({m["text"] for m in geo["measurements"]},{f"R = {R} cm",f"{deg}°"})
            self.assertIn(f"Cung lớn {a}{b} = {deg}°",[m["description"] for m in geo["measurements"]])
            html=render_geogebra(spec)
            self.assertIn("layoutData.sector_polygons",html)
            node=shutil.which("node")
            if node:
                inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
                subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)
        for bad in [p.replace("240°","180°"),p.replace("240°","360°"),p.replace("240°","120°"),
                    p.replace("Cung lớn MN có số đo","Góc ở tâm MHN bằng"),
                    p.replace("cung lớn MN.","cung lớn MP."),
                    p.replace("hình quạt tròn ứng với cung lớn MN","hình quạt tròn HMN"),
                    p.replace("a) Tính","Vẽ thêm dây MP. a) Tính")]:
            with self.subTest(problem=bad),self.assertRaises(GeometryPlanError):
                verified_local_geometry(bad)

    def test_ggb0864_arc_label_near_compact_sweep_without_minor_arc_regression(self):
        import math, json, re, shutil, subprocess
        from pathlib import Path
        from geometry_plan_v61 import verified_local_geometry
        from geometry_geogebra_v60 import measurement_layout_geometry, drawing_bounds
        p="Cho đường tròn (H; 8 cm). Cung lớn MN có số đo 240°. a) Tính độ dài cung lớn MN. b) Tính diện tích hình quạt tròn ứng với cung lớn MN."
        q="Cho đường tròn (I; 6 cm). Cung nhỏ CD có số đo 135°. a) Tính độ dài cung nhỏ CD. b) Tính diện tích hình quạt tròn ICD."
        t="Cho đường tròn (K; 9 cm). Lấy hai điểm A và B thuộc đường tròn (K) sao cho góc AKB bằng 100°. a) Tính độ dài cung nhỏ AB. b) Tính diện tích hình quạt tròn KAB."
        cases=[]
        for problem,deg,preferred in [(p,240,.30),(p.replace("240°","270°"),270,.30),(p.replace("240°","181°"),181,.30),(p.replace("240°","300°"),300,.30),(p.replace("240°","350°"),350,.30),(p.replace("240°","359°"),359,.30),(q,135,.76),(t,100,None)]:
            spec=verified_local_geometry(problem)
            geo=measurement_layout_geometry(spec)
            angle=next(m for m in geo["measurements"] if m["text"]==f"{deg}°")
            self.assertEqual(len(geo["angle_markers"]),int(deg<180))
            self.assertEqual(len(geo["sweep_markers"]),int(deg>180))
            if preferred is None:
                self.assertIsNone(angle["arc_attachment"])
                self.assertAlmostEqual(math.hypot(*angle["anchor"])/spec["R"],.48)
            else:
                attachment=angle["arc_attachment"]
                self.assertAlmostEqual(attachment["sweep"],math.radians(deg))
                self.assertEqual(attachment["preferred"],preferred)
                self.assertEqual(attachment["marker_ratio"],.19 if deg>180 else None)
                self.assertAlmostEqual(math.hypot(*angle["anchor"])/spec["R"],preferred)
                self.assertIn("Cung ",angle["description"])
            html=render_geogebra(spec)
            self.assertIn("arcAttachment:item.arc_attachment?",html)
            cases.append({"geo":geo,"bounds":drawing_bounds(spec),"degree":deg})
        node=shutil.which("node")
        if not node:
            self.skipTest("Node.js not available")
        js=r"""
const assert=require('node:assert/strict');
const {layoutMeasurementLabels,layoutPointNames}=require(process.argv[1]);
const cases=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const {geo,bounds,degree} of cases) for(const width of [300,344,360,600]){
 const height=300,[xmin,xmax,ymin,ymax]=bounds,scale=Math.max((xmax-xmin)/width,(ymax-ymin)/height)*1.28;
 const project=([x,y])=>[width/2+(x-(xmin+xmax)/2)/scale,height/2-(y-(ymin+ymax)/2)/scale];
 const obstacles={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
 obstacles.nameBoxes=layoutPointNames(obstacles.points.map(point=>({point,w:14,h:20})),obstacles,width,height);
 assert.ok(obstacles.nameBoxes.every(Boolean));
 const items=geo.measurements.map(m=>({anchor:project(m.anchor),attachment:m.attachment?m.attachment.map(project):null,
 arcAttachment:m.arc_attachment?{...m.arc_attachment,center:project(m.arc_attachment.center),start:project(m.arc_attachment.start)}:null,
 w:m.text.startsWith('R = ')?65:degree>180?30:36,h:degree>180&&!m.text.startsWith('R = ')?15:20}));
 const placed=layoutMeasurementLabels(items,obstacles,width,height);
 assert.ok(placed.every(Boolean),'all arc and radius labels must fit');
 for(const [i,r] of placed.entries()){
   for(const n of obstacles.nameBoxes)assert.ok(r.x+r.w<=n.x||n.x+n.w<=r.x||r.y+r.h<=n.y||n.y+n.h<=r.y);
   for(const [a,b] of obstacles.lines)for(let j=0;j<=80;j++){
     const x=a[0]+(b[0]-a[0])*j/80,y=a[1]+(b[1]-a[1])*j/80;
     assert.ok(!(x>r.x-2&&x<r.x+r.w+2&&y>r.y-2&&y<r.y+r.h+2));
   }
   for(const [j,other] of placed.entries())if(i!==j)
     assert.ok(r.x+r.w<=other.x||other.x+other.w<=r.x||r.y+r.h<=other.y||other.y+other.h<=r.y);
   const attachment=items[i].arcAttachment;
   if(!attachment)continue;
   const {center,start,sweep,preferred}=attachment;
   const R=Math.hypot(start[0]-center[0],start[1]-center[1]);
   const x=r.x+r.w/2-center[0],y=r.y+r.h/2-center[1];
   const ratio=Math.hypot(x,y)/R;
   if(degree>180){
     assert.ok(ratio>.19&&ratio<=.48,'major arc label must remain near center sweep');
     const marker=attachment.marker_ratio*R;
     const ux=x/(ratio*R),uy=y/(ratio*R);
     const edgeGap=ratio*R-marker-(Math.abs(ux)*r.w/2+Math.abs(uy)*r.h/2);
     assert.ok(edgeGap>=3.99&&edgeGap<=12.01,'label edge must stay close to sweep marker');
   } else {
     assert.ok(ratio>=.72-1e-8&&ratio<=.92,'minor arc label must remain near circumference');
   }
   const theta=Math.atan2(start[1]-center[1],start[0]-center[0]);
   const t=((theta-Math.atan2(y,x)+2*Math.PI)%(2*Math.PI))/sweep;
   assert.ok(t>=.299&&t<=.701,'label must remain on the selected arc');
 }
}
"""
        path=Path(__file__).resolve().parents[1]/"geometry_label_layout_v61.js"
        subprocess.run([node,"-e",js,str(path)],input=json.dumps(cases),text=True,check=True,capture_output=True)
        inline=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
        subprocess.run([node,"--check"],input=inline,text=True,check=True,capture_output=True)

if __name__=="__main__":
    unittest.main()
