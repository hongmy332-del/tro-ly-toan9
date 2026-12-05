"""End-to-end completion: latest screenshot reports 'done' but completed=false.

The checker is ONLY for one B14+B16 chord/tangent problem, not for
arbitrary geometry problems. Evidence must come from student turns.
"""
import json
import unittest
from unittest.mock import patch

from circle_tutor import ask_tutor
from b14_b16_completion_v56 import assess_chord_tangent_completion, completion_gate
from telemetry_v55 import event_from_turn
from pedagogy_audit_v55 import audit_turn

P=("Cho đường tròn (O), dây PQ không đi qua tâm. "
   "I là trung điểm của dây PQ. Tiếp tuyến tại P cắt đường thẳng OI ở M. "
   "Chứng minh MQ cũng là tiếp tuyến của đường tròn (O).")
S2=("Em xét hai tam giác OIP và OIQ: OP = OQ (bán kính), "
    "IP = IQ (vì I là trung điểm của PQ), OI là cạnh chung. "
    "Suy ra hai tam giác bằng nhau theo trường hợp c.c.c. "
    "Vì P, I, Q thẳng hàng nên em suy ra OI vuông góc PQ. "
    "Em đã chứng minh được bước này. Tiếp theo em làm gì?")
S3=("Em có OI vuông góc PQ tại I và IP = IQ. "
    "Do M thuộc đường thẳng OI, suy ra MI là đường trung trực "
    "của đoạn PQ. Vì vậy MP = MQ. Tiếp theo em cần xét hai tam giác nào?")
S4=("Em xét hai tam giác OPM và OQM. Ta có OP = OQ (bán kính), "
    "MP = MQ (đã chứng minh), OM là cạnh chung. "
    "Suy ra hai tam giác OPM và OQM bằng nhau theo trường hợp c.c.c. "
    "Em đã chứng minh được bước này. Tiếp theo em làm gì?")
S5=("Em có hai tam giác OPM và OQM bằng nhau theo trường hợp c.c.c. "
    "Suy ra góc OQM = góc OPM (hai góc tương ứng). "
    "Vì MP là tiếp tuyến của đường tròn (O) tại P nên OP vuông góc MP, "
    "suy ra góc OPM = 90 độ. Do đó góc OQM = 90 độ, hay OQ vuông góc MQ. "
    "Mà Q thuộc đường tròn (O), nên MQ là tiếp tuyến của đường tròn (O) tại Q. "
    "Em đã hoàn thành bài toán. Thầy cô hãy kiểm tra toàn bộ lập luận của em "
    "có đúng và đầy đủ không. Nếu còn thiếu bước nào, hãy chỉ rõ để em tự sửa.")


def student_msgs(*turns):
    return [{"role":"student","text":s} for s in turns]


class B14B16BoundedCompletionTests(unittest.TestCase):
    def test_five_turn_real_case_marks_verified_no_model(self):
        msgs=student_msgs(S2,S3,S4,S5)
        direct=assess_chord_tangent_completion(P,S5,msgs,["b14","b16"])
        self.assertIsNotNone(direct)
        self.assertTrue(direct[2])
        self.assertEqual(direct[1],"verified_5_steps")
        with patch("circle_tutor.ai_is_enabled",side_effect=AssertionError(
            "Rule-verified completion should not call Gemini"
        )):
            reply,source,meta=ask_tutor(P,S5,"b16",msgs,5,True,phase="S1")
        self.assertTrue(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertFalse(meta["ai_used"])
        self.assertEqual(meta["fallback_reason"],"v56_interlesson_completion")
        self.assertEqual(meta["interlesson_completion_check"],"verified_5_steps")
        self.assertIn("tiếp tuyến",reply)
        self.assertIn("góc",reply)
        self.assertIn("Kiểm chứng hoàn thành liên bài",source)
        msgs.append({"role":"assistant","text":reply})
        a=audit_turn(lesson="b16",problem=P,student_step=S5,
                     reply=reply,messages=msgs,meta=meta)
        ev=event_from_turn(revision="ce8354b5",lesson="b16",
                           phase="S1",turn=5,source=source,
                           meta=meta,use_ai=True,audit=a)
        self.assertTrue(ev["completed"])
        self.assertFalse(ev["closed"])
        self.assertEqual(ev["interlesson_completion_check"],"verified_5_steps")
        self.assertEqual(ev["channel"],"verifier")
        blob=json.dumps(ev,ensure_ascii=False)
        for private in ("Em có hai tam giác", "Thầy cô", "OP vuông góc",
                        "chứng minh MQ"):
            self.assertNotIn(private,blob)

    def test_missing_or_wrong_steps_never_certified(self):
        scenarios=[
            (student_msgs(S3,S4,S5),"chord_congruence"),
            (student_msgs(S2,S4,S5),"perpendicular_bisector"),
            (student_msgs(S2,S3,S5),"tangent_triangles_congruence"),
            (student_msgs(S2,S3,S4,
                S5.replace("OQ vuông góc MQ","OQ không vuông góc MQ")
                  .replace("góc OQM = 90 độ","góc OQM chưa xác định")),
             "tangent_criterion"),
            (student_msgs(S5),"chord_congruence"),
            (student_msgs(S2,S3,S4,
                "Em đã hoàn thành bài toán, em muốn kết luận MQ là tiếp tuyến."),
             "tangent_criterion"),
        ]
        for msgs,missing in scenarios:
            with self.subTest(expected=missing):
                res=assess_chord_tangent_completion(P,msgs[-1]["text"],msgs,["b14","b16"])
                self.assertIsNotNone(res)
                self.assertFalse(res[2])
                self.assertEqual(res[1],missing)
        # A completion request without the final proof must be evaluated,
        # but NEVER marked completed merely because the pupil says "done".
        review = assess_chord_tangent_completion(
            P,"Em đã hoàn thành bài toán.",student_msgs(S2,S3,S4),["b14","b16"])
        self.assertIsNotNone(review)
        self.assertFalse(review[2])
        self.assertEqual(review[1],"tangent_criterion")

    def test_assistant_must_not_supply_missing_student_evidence(self):
        msgs=student_msgs(S2,S4,S5)
        msgs.insert(1,{"role":"assistant","text":S3})
        res=assess_chord_tangent_completion(P,S5,msgs,["b14","b16"])
        self.assertEqual(res[1],"perpendicular_bisector")
        self.assertFalse(res[2])

    def test_metadata_gate_and_polite_review_request(self):
        self.assertEqual(completion_gate(P,S5,["b14","b16"]),
                         "review_intent_matched")
        self.assertEqual(completion_gate(P,"Em chưa biết bắt đầu từ đâu.",
                                         ["b14","b16"]),
                         "not_review_turn")
        self.assertEqual(completion_gate("Tính độ dài cung AB.",S5,["b14","b16"]),
                         "out_of_scope")
        short="Em đã hoàn thành. Hãy kiểm tra giúp em; em chưa rõ bước cuối."
        p=assess_chord_tangent_completion(
            P, short, student_msgs(S2,S3,S4,short), ["b14","b16"])
        self.assertIsNotNone(p)
        self.assertFalse(p[2])
        self.assertEqual(p[1],"tangent_criterion")

    def test_complete_proof_single_new_student_message_is_supported(self):
        # A learner may paste one complete proof after a Streamlit refresh.
        # The checker must verify content, not hard-code a 5-turn sequence.
        full=" ".join([S2, S3, S4, S5])
        got=assess_chord_tangent_completion(P,full,
                                            student_msgs(full),["b14","b16"])
        self.assertIsNotNone(got)
        self.assertEqual(got[1],"verified_5_steps")
        self.assertTrue(got[2])

    def test_false_positive_does_not_complete_without_actual_proof(self):
        false_positive=(
            "Em đã hoàn thành bài toán. Vì MP là tiếp tuyến tại P nên MQ "
            "cũng là tiếp tuyến tại Q, thầy cô hãy kiểm tra giúp em."
        )
        out=assess_chord_tangent_completion(
            P,false_positive,student_msgs(false_positive),["b14","b16"])
        self.assertIsNotNone(out)
        self.assertFalse(out[2])
        self.assertEqual(out[1],"chord_congruence")

    def test_no_cross_task_completion(self):
        other=("Cho đường tròn (O), tiếp tuyến MA và MB tại A, B. "
               "Chứng minh MA = MB.")
        self.assertIsNone(assess_chord_tangent_completion(
            other,S5,student_msgs(S2,S3,S4,S5),["b14","b16"]))
        self.assertIsNone(assess_chord_tangent_completion(
            P,S5,student_msgs(S2,S3,S4,S5),["b16"]))

    def test_nonfinal_student_step_remains_exploratory(self):
        self.assertIsNone(assess_chord_tangent_completion(
            P,S4,student_msgs(S2,S3,S4),["b14","b16"]))


if __name__=="__main__":
    unittest.main()
