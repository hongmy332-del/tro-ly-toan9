"""Independent numeric oracles and model-format regressions; never call AI."""
import math
import json
import sys
import types
import unittest
from unittest.mock import patch
from circle_tutor import ask_tutor, _ai_reply_validation_reason
from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
from geometry_geogebra_v60 import construction_options, commands
from test_tutor_regression_gate import fake_gemini_failure, tutor, REPAIR, WRONG

# Each scenario uses its own explicitly calculated reference, not the tutor's
# claimed answer or the engine's classification. No approved A/B exam contents.
def cases():
    for R in (4, 6, 8, 10, 12):
        for d, correct, wrong in [(R-1,"trong","ngoài"),(R,"trên","ngoài"),(R+1,"ngoài","trong")]:
            yield ("b13",f"Cho đường tròn (K; {R} cm). Lấy điểm M sao cho KM = {d} cm. Xác định vị trí của điểm M đối với đường tròn (K).",
                   f"Điểm M nằm {correct} đường tròn (K).",f"Điểm M nằm {wrong} đường tròn (K).",("point",R,d))
        deg=60+R*5
        yield ("b14",f"Cho đường tròn (K; {R} cm). Cung nhỏ AB có số đo {deg}°. Tính số đo cung lớn AB.",
               f"Số đo cung lớn AB = {360-deg}°.",f"Số đo cung lớn AB = {deg}°.",("arc",R,deg))
        yield ("b15",f"Cho đường tròn (K; {R} cm). Cung nhỏ AB có số đo 90°. Tính diện tích hình quạt tròn KAB.",
               f"S = {R*R//4}π cm².",f"S = {R*R}π cm².",("arc",R,90))
        r=R//2
        yield ("b15",f"Cho hai đường tròn đồng tâm K có bán kính lần lượt là {R} cm và {r} cm. Tính diện tích hình vành khuyên.",
               f"S = {R*R-r*r}π cm².",f"S = {(R-r)**2}π cm².",("annulus",R,r))
        for d,correct,wrong in [(R-1,"cắt đường tròn (K) tại hai điểm","tiếp xúc đường tròn (K)"),(R,"tiếp xúc đường tròn (K)","cắt đường tròn (K) tại hai điểm"),(R+1,"không giao nhau với đường tròn (K)","tiếp xúc đường tròn (K)")]:
            yield ("b16",f"Cho đường tròn (K; {R} cm). Đường thẳng a cách K {d} cm. Xác định vị trí tương đối của đường thẳng a và đường tròn (K).",
                   f"Đường thẳng a {correct}.",f"Đường thẳng a {wrong}.",("line",R,d))
        for d,correct,wrong in [(R-r-1,"đựng nhau","tiếp xúc trong"),(R-r,"tiếp xúc trong","tiếp xúc ngoài"),(R,"cắt nhau tại hai điểm","tiếp xúc ngoài"),(R+r,"tiếp xúc ngoài","cắt nhau tại hai điểm"),(R+r+1,"ngoài nhau","tiếp xúc ngoài")]:
            yield ("b17",f"Cho hai đường tròn (K; {R} cm) và (I; {r} cm). Biết KI = {d} cm. Xác định vị trí tương đối của hai đường tròn.",
                  f"Hai đường tròn {correct}.",f"Hai đường tròn {wrong}.",("circles",R,r,d))

class QualityGeometryV75(unittest.TestCase):
    def test_70_numeric_cases_280_tutor_turns_and_geometry(self):
        seen=0
        for lesson,problem,right,wrong,oracle in cases():
            with self.subTest(lesson=lesson,oracle=oracle):
                seen+=1
                # Independent stages plus sequential wrong→correct→T3 model.
                history=[]; model={}
                for step,stage,verified in [
                    ("Em chưa biết bắt đầu.","exploring",False),
                    ("Em kết luận "+wrong,"concluded",False),
                    ("Em kết luận "+right,"concluded",True),
                    ("Em muốn trình bày lời giải.","writing",False),
                ]:
                    history.append({"role":"student","text":step})
                    with patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("No network")):
                        reply,source,meta=ask_tutor(problem,step,lesson,history,len(history),False,learner_model=model)
                    model=meta["learning"]
                    self.assertEqual(model["pedagogy_state"]["stage"],stage)
                    self.assertEqual(model["v62_result_verified"],verified,reply)
                    self.assertIn("V6.2",source)
                    self.assertFalse(meta["lesson_completed"] or meta["session_closed"] or meta["ai_used"])
                    self.assertEqual(reply.count("?"),1)
                    history.append({"role":"assistant","text":reply})
                spec=next(iter(construction_options(problem).values()),None)
                if spec is None: spec=verified_local_geometry(problem)
                self.assertFalse(spec["review_required"])
                self.assertTrue(commands(spec))
                typ,R,*values=oracle
                pts=spec["points"]; center=pts["K"]
                self.assertTrue(all(math.isfinite(v) for pt in pts.values() for v in pt))
                self.assertAlmostEqual(spec["R"],R)
                if typ=="point":
                    self.assertAlmostEqual(math.dist(center,pts["M"]),values[0])
                elif typ=="arc":
                    a,b=pts["A"],pts["B"]
                    u,v=[a[i]-center[i] for i in (0,1)],[b[i]-center[i] for i in (0,1)]
                    self.assertAlmostEqual(math.hypot(*u),R)
                    self.assertAlmostEqual(math.hypot(*v),R)
                    self.assertAlmostEqual(sum(x*y for x,y in zip(u,v))/(R*R),math.cos(math.radians(values[0])),places=7)
                elif typ=="line":
                    a,b=spec["display_lines"][0]
                    u=(b[0]-a[0],b[1]-a[1]); v=(center[0]-a[0],center[1]-a[1])
                    self.assertAlmostEqual(abs(u[0]*v[1]-u[1]*v[0])/math.hypot(*u),values[0])
                elif typ=="annulus":
                    self.assertEqual(sorted(radius for _,radius in spec["circles"]),[values[0],R])
                    self.assertEqual({o for o,_ in spec["circles"]},{"K"})
                elif typ=="circles":
                    r,d=values
                    self.assertAlmostEqual(math.dist(center,pts["I"]),d)
                    self.assertEqual(dict(spec["circles"]),{"K":R,"I":r})
        self.assertEqual(seen,70)

    def test_markup_solution_formats_and_one_hint(self):
        unsafe=["**Lời giải:** Ta có dữ kiện, sau đó tính kết quả?",
                "## Đáp án: Hãy đọc kết quả vừa tính được?",
                "1. Tính bán kính theo đề.\n2. Thay vào công thức. Em đã hiểu chưa?",
                "**Bước 1:** Xác định dữ kiện. Em hãy làm theo?"]
        for stage in ("exploring","concluded","writing"):
            for text in unsafe:
                with self.subTest(stage=stage,text=text):
                    self.assertEqual(_ai_reply_validation_reason(text,stage),"solution_format")
            self.assertIsNone(_ai_reply_validation_reason("Em hãy giải thích tại sao OH vuông góc với AB?",stage))

    def test_mocked_model_cannot_bypass_format_gate(self):
        module_map=fake_gemini_failure()
        for answer in ["**Lời giải:** OH bằng 6 cm theo Pythagore. Em hiểu chưa?",
                       "1. Tính AH = 8 cm.\n2. Tính OH = 6 cm. Em hiểu chưa?"]:
            with self.subTest(answer=answer),patch.dict(sys.modules,module_map),patch("circle_tutor.ai_is_enabled",return_value=True),patch("circle_tutor.secret_value",return_value="TEST_ONLY"),patch("circle_tutor.generate_with_legacy_replacement",return_value=(types.SimpleNamespace(text=json.dumps({"reply":answer},ensure_ascii=False)),"synthetic-model",False)) as mocked:
                reply,source,meta=tutor(REPAIR,WRONG,use_ai=True)
                mocked.assert_called_once()
                self.assertFalse(meta["ai_used"] or meta["lesson_completed"] or meta["session_closed"])
                self.assertEqual(meta["fallback_reason"],"solution_format")
                self.assertNotEqual(reply,answer)

if __name__=="__main__":unittest.main()
