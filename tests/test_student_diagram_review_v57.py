"""V5.7: only observations from Gemini, never a proof certificate."""
import json
import unittest
from image_reader import parse_student_diagram_review, ImageReadingError

class PhotoReviewTests(unittest.TestCase):
    def test_model_verdict_is_removed(self):
        x=parse_student_diagram_review(json.dumps({
            "observed":["O","P","Q"],"possible_mismatches":["Chưa thấy M"],
            "uncertain":["Nhãn I mờ"],"image_quality":"cần kiểm tra",
            "verdict":"correct","score":100,"answer":"MQ là tiếp tuyến"},ensure_ascii=False))
        self.assertEqual(x["review_status"],"requires_teacher_or_student_confirmation")
        self.assertNotIn("verdict",x)
        self.assertNotIn("score",x)
        self.assertNotIn("answer",x)
        self.assertEqual(x["observed"],["O","P","Q"])
    def test_code_fence_and_bad_data(self):
        j='{"observed":["PQ"],"possible_mismatches":[],"uncertain":[]}'
        x=parse_student_diagram_review(chr(96)*3+"json\n"+j+"\n"+chr(96)*3)
        self.assertEqual(x["observed"],["PQ"])
        with self.assertRaises(ImageReadingError):
            parse_student_diagram_review("not JSON")
        with self.assertRaises(ImageReadingError):
            parse_student_diagram_review("[]")
    def test_fields_bounded(self):
        x=parse_student_diagram_review(json.dumps({
            "observed":["x"*1000]*25,"possible_mismatches":"bad",
            "uncertain":[2,None,"mờ"],"image_quality":"a"*300}))
        self.assertEqual(len(x["observed"]),7)
        self.assertTrue(all(len(z)<=180 for z in x["observed"]))
        self.assertEqual(x["possible_mismatches"],[])
        self.assertEqual(x["uncertain"],["mờ"])
        self.assertLessEqual(len(x["image_quality"]),45)

if __name__ == "__main__":
    unittest.main()
