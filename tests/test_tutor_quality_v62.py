"""Independent V6.2 regression matrix on verified named tasks.
Offline / mocked model policy; not an empirical Gemini or student study.
"""
import unittest
from unittest.mock import patch
from circle_tutor import ask_tutor, _ai_reply_validation_reason
from pedagogical_controller import analyze_pedagogical_state
from tutor_quality_v62 import task_from_geometry, read_claim, compare_claim

CASES=[
 ("b13","Cho đường tròn (K; 5 cm). Lấy điểm M sao cho KM = 3 cm. Xác định vị trí của điểm M đối với đường tròn (K).","Điểm M nằm trong đường tròn (K).","Điểm M nằm ngoài đường tròn (K).","KM"),
 ("b14","Cho đường tròn (K; 6 cm). Cung nhỏ AB có số đo 100°. Tính số đo cung lớn AB.","Số đo cung lớn AB = 260°.","Số đo cung lớn AB = 100°.","cung"),
 ("b15","Cho đường tròn (K; 6 cm). Cung nhỏ AB có số đo 90°. Tính diện tích hình quạt tròn KAB.","S = 9π cm².","S = 12π cm².","hình quạt"),
 ("b15","Cho đường tròn (K; 6 cm). Cung nhỏ AB có số đo 90°. Tính độ dài cung nhỏ AB.","l = 3π cm.","l = 9π cm.","cung"),
 ("b15","Cho hai đường tròn đồng tâm K có bán kính lần lượt là 6 cm và 3 cm. Tính diện tích hình vành khuyên.","S = 27π cm².","S = 9π cm².","diện tích"),
 ("b16","Cho đường tròn (K; 5 cm). Đường thẳng a cách K 3 cm. Xác định vị trí tương đối của đường thẳng a và đường tròn (K).","Đường thẳng a cắt đường tròn (K) tại hai điểm.","Đường thẳng a tiếp xúc đường tròn (K).","khoảng cách"),
 ("b17","Cho hai đường tròn (K; 6 cm) và (I; 3 cm). Biết KI = 7 cm. Xác định vị trí tương đối của hai đường tròn.","Hai đường tròn cắt nhau tại hai điểm.","Hai đường tròn tiếp xúc ngoài.","KI"),
]
class TestTutorQualityV62(unittest.TestCase):
    def ask(self,p,step,lid,model=None,history=None,ai=False):
        return ask_tutor(p,step,lid,[*(history or []),{"role":"student","text":step}],1,ai,learner_model=model or {})
    def test_35_named_task_intents_and_claims(self):
        for lid,p,right,wrong,term in CASES:
            for phase,step,expected in [
                ("exploring","Em chưa biết bắt đầu.",None),
                ("concluded","Em kết luận "+right,True),
                ("concluded","Em kết luận "+wrong,False),
                ("writing","Em muốn trình bày lời giải.",None),
                ("exploring","Em chưa hiểu, gợi ý cho em.",None)]:
                with self.subTest(lesson=lid,step=step):
                    reply,source,meta=self.ask(p,step,lid)
                    self.assertIn("V6.2",source)
                    self.assertEqual(meta["learning"]["pedagogy_state"]["stage"],phase)
                    self.assertFalse(meta["lesson_completed"])
                    self.assertFalse(meta["session_closed"])
                    self.assertEqual(reply.count("?"),1)
                    if expected is not None:
                        self.assertEqual(meta["learning"]["v62_result_verified"],expected)
                        self.assertFalse(meta["learning"]["pedagogy_state"]["conclusion_verified"])
                        self.assertIn("chưa phù hợp" if not expected else "đúng với dữ kiện",reply)
                    if phase=="exploring":self.assertIn(term.lower(),reply.lower())
    def test_14_exact_claim_checks_not_ai_proof(self):
        for lid,p,right,wrong,_ in CASES:
            for claim,expected in [(right,True),(wrong,False)]:
                with self.subTest(lid=lid,claim=claim):
                    task=task_from_geometry(p,claim,{})
                    self.assertIsNotNone(task)
                    self.assertEqual(compare_claim(task,read_claim(task,claim)),expected)
    def test_missing_and_wrong_unit_not_verified(self):
        _,p,*_=CASES[2]
        for claim in ["S = 9π.","S = 9π cm.","S = 9 cm².","S = 12π cm²."]:
            with self.subTest(claim=claim):
                reply,_,meta=self.ask(p,claim,"b15")
                self.assertFalse(meta["learning"]["v62_result_verified"])
                self.assertFalse(meta["lesson_completed"])
    def test_named_arc_multiturn_part_isolation(self):
        p="Cho đường tròn (K; 6 cm). Cung nhỏ AB có số đo 100°. a) Tính số đo cung lớn AB. b) Tính diện tích hình quạt tròn ứng với cung lớn AB."
        r,_,m=self.ask(p,"Số đo cung lớn AB = 260°.","b14")
        self.assertTrue(m["learning"]["v62_result_verified"])
        r,_,m=self.ask(p,"Em chuyển sang câu b.","b14",m["learning"],[{"role":"student","text":"Số đo cung lớn AB = 260°."}])
        self.assertEqual(m["learning"]["v62_active_part"],"b")
        self.assertEqual(m["lesson"],"b15")
        self.assertEqual(m["learning"]["pedagogy_state"]["stage"],"exploring")
        self.assertFalse(m["learning"]["v62_result_verified"])
        self.assertNotIn("26π",r)
        r,_,m=self.ask(p,"S = 26π cm².","b14",m["learning"])
        self.assertTrue(m["learning"]["v62_result_verified"])
        self.assertFalse(m["lesson_completed"])
    def test_ai_guard_one_question_and_multiline_solution(self):
        for stage in ["exploring","concluded","writing"]:
            with self.subTest(stage=stage):
                self.assertEqual(_ai_reply_validation_reason("Em hãy xác định bán kính? Em hãy tính độ dài cung?",stage),"too_many_questions")
                self.assertEqual(_ai_reply_validation_reason("Ta có dữ kiện đã cho.\nBước 1: tính bán kính.",stage),"solution_format")
    def test_explicit_restart_clears_old_claim_and_writing(self):
        for stage in ["exploring","concluded","writing"]:
            s=analyze_pedagogical_state("Em muốn tìm lại hướng giải.",[{"role":"student","text":"Em kết luận hai đường tròn tiếp xúc ngoài."}],{"stage":stage,"conclusion_verified":True})
            self.assertEqual(s["stage"],"exploring")
            self.assertFalse(s["student_claims_conclusion"])
            self.assertFalse(s["conclusion_verified"])
    def test_ambiguous_or_wrong_object_not_certified(self):
        checks=[
            (0,"Điểm P nằm trong đường tròn (K)."),
            (1,"Số đo cung nhỏ AB = 260°."),
            (1,"Số đo cung lớn AC = 260°."),
            (2,"l = 9π cm²."),
            (3,"S = 3π cm."),
            (5,"Đường thẳng a cắt đường tròn (K) tại một điểm."),
            (6,"Hai đường tròn (A) và (B) cắt nhau tại hai điểm."),
        ]
        for i,claim in checks:
            lid,p,*_=CASES[i]
            with self.subTest(claim=claim):
                task=task_from_geometry(p,claim,{})
                self.assertIsNone(compare_claim(task,read_claim(task,claim)))
        p="Cho đường tròn (K; 6 cm). Cung nhỏ AB có số đo 100,1°. Tính số đo cung lớn AB."
        task=task_from_geometry(p,"Số đo cung lớn AB = 259,9°.",{})
        self.assertTrue(compare_claim(task,read_claim(task,"Số đo cung lớn AB = 259,9°.")))

    def test_deterministic_named_claim_does_not_call_model(self):
        for lid,p,right,_,_ in CASES:
            with self.subTest(lid=lid),patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("Verified rule must not call Gemini")) as ai:
                r,_,m=self.ask(p,"Em kết luận "+right,lid,ai=True)
                ai.assert_not_called()
                self.assertFalse(m["ai_used"])
                self.assertTrue(m["learning"]["v62_result_verified"])

if __name__=="__main__":
    unittest.main()
