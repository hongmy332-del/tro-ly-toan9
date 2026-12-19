import csv
import io
import unittest
from research_protocol_v71 import *
from research_data_v59 import RUBRIC_KEYS

PLAN = ("synthetic", "TEST01", 3, "c4d02af7")
def encode(rows):
    out=io.StringIO()
    w=csv.DictWriter(out, fieldnames=COLUMNS)
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")

class CohortTest(unittest.TestCase):
    def test_blank_has_no_outcome(self):
        r=inspect_cohort(cohort_template(*PLAN),*PLAN)
        self.assertEqual(r["neither"],3)
        self.assertIsNone(r["paired_mean_delta"])
        self.assertEqual(r["paired_n"],0)
    def test_counterbalance(self):
        rows=planned_rows(*PLAN)
        self.assertEqual([r["form"] for r in rows],["A","B","B","A","A","B"])
    def test_paired_missing_and_zero(self):
        rows=planned_rows(*PLAN)
        for index,scores in [(0,[1,1,1,0,1]),(1,[2,2,3,2,3]),(2,[0]*5),(5,[3]*5)]:
            rows[index].update(zip(RUBRIC_KEYS,map(str,scores)))
        r=inspect_cohort(encode(rows),*PLAN)
        self.assertEqual((r["paired_n"],r["before_only"],r["after_only"]),(1,1,1))
        self.assertEqual((r["paired_mean_before"],r["paired_mean_after"],r["paired_mean_delta"]),(4,12,8))
        self.assertEqual(r["improved"],1)
        self.assertNotIn("HS01",summary_csv(r).decode())
        self.assertIn("synthetic",summary_csv(r).decode())
    def test_mismatched_or_malformed(self):
        for field,value in [("dataset_kind","study"),("batch","REAL01"),("revision","1234567"),
                            ("form","B"),("study_code","HS99"),("planned_n","4"),
                            (RUBRIC_KEYS[0],"=1+2"),(RUBRIC_KEYS[0],"1")]:
            rows=planned_rows(*PLAN);rows[0][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                inspect_cohort(encode(rows),*PLAN)
        rows=planned_rows(*PLAN)
        for bad in [rows[:-1],rows+[rows[0]]]:
            with self.assertRaises(ValueError):inspect_cohort(encode(bad),*PLAN)
        with self.assertRaises(ValueError):
            inspect_cohort(cohort_template(*PLAN),"study",*PLAN[1:])
        with self.assertRaises(ValueError):inspect_cohort(b"schema,study_code",*PLAN)
    def test_decline_and_unchanged(self):
        rows=planned_rows(*PLAN)
        for i,score in enumerate((3,1,2,2,1,3)):
            rows[i].update(dict.fromkeys(RUBRIC_KEYS,str(score)))
        r=inspect_cohort(encode(rows),*PLAN)
        self.assertEqual((r["improved"],r["unchanged"],r["declined"]),(1,1,1))
        self.assertEqual(r["median_delta"],0)
    def test_validate_plan(self):
        for plan in [("test","TEST01",3,"c4d02af7"),("study","=1",3,"c4d02af7"),
                     ("study","DOT01",0,"c4d02af7"),("study","DOT01",3,"unknown")]:
            with self.assertRaises(ValueError):cohort_template(*plan)
    def test_40_students(self):
        plan=("study","DOT01",40,"c4d02af7")
        rows=planned_rows(*plan)
        for r in rows:r.update(dict.fromkeys(RUBRIC_KEYS,"2"))
        report=inspect_cohort(encode(rows),*plan)
        self.assertEqual((report["paired_n"],report["unchanged"],report["paired_mean_delta"]),(40,40,0))
        self.assertEqual(len(list(csv.DictReader(io.StringIO(summary_csv(report).decode("utf-8-sig"))))),6)

if __name__=="__main__":unittest.main()
