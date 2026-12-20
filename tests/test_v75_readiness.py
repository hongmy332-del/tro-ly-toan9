"""Tests of the preparation/report add-on with synthetic fixtures only."""
import csv
import io
import unittest
from research_protocol_v71 import planned_rows, COLUMNS, cohort_template, inspect_cohort
from research_data_v59 import RUBRIC_KEYS
from research_readiness_v75 import plan_counts, preparation_text, descriptive_text

REV="a2f0210b"

def fixture(kind,n,scored):
    rows=planned_rows(kind,"DOT01" if kind=="study" else "TEST01",n,REV)
    for i,values in scored.items():
        rows[i].update(zip(RUBRIC_KEYS,map(str,values)))
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=COLUMNS,lineterminator="\n")
    w.writeheader();w.writerows(rows)
    return f.getvalue().encode("utf-8-sig")

class ReadinessV75(unittest.TestCase):
    def test_40_balanced_two_phase_plan_and_unmodified_csv(self):
        c=plan_counts("study","DOT01",40,REV)
        self.assertEqual(c,dict(planned_n=40,rows=80,A_before=20,B_before=20,A_after=20,B_after=20))
        rows=list(csv.DictReader(io.StringIO(cohort_template("study","DOT01",40,REV).decode("utf-8-sig"))))
        self.assertEqual(len(rows),80)
        self.assertTrue(all(all(row[k]=="" for k in RUBRIC_KEYS) for row in rows))
        for n in (1,2,3,39,40,41,100):
            d=plan_counts("synthetic","TEST01",n,REV)
            self.assertEqual(d["rows"],2*n)
            self.assertEqual(d["A_before"],d["B_after"])
            self.assertEqual(d["B_before"],d["A_after"])
            self.assertEqual(d["A_before"],(n+1)//2)
            self.assertEqual(d["B_before"],n//2)

    def test_preparation_not_consent_and_fixed_version_warning(self):
        text=preparation_text("study","DOT01",40,REV,REV)
        for term in ["20; B trước/A sau: 20","80","35","30","không chatbot","không phải xác nhận","[ ]","không phải phân nhóm ngẫu nhiên"]:
            self.assertIn(term,text)
        self.assertNotIn("CẢNH BÁO",text)
        self.assertIn("CẢNH BÁO",preparation_text("study","DOT01",40,REV,"unknown"))
        self.assertIn("GIẢ LẬP",preparation_text("synthetic","TEST01",3,REV,REV))
        self.assertNotIn("HS01",text)
        with self.assertRaises(ValueError):preparation_text("study","=BAD",40,REV,REV)

    def test_report_matches_existing_paired_calculation_and_keeps_missing(self):
        report=inspect_cohort(fixture("synthetic",3,{0:[1,1,1,0,1],1:[2,2,3,2,3],2:[0]*5}),"synthetic","TEST01",3,REV)
        value=descriptive_text(report)
        for term in ["GIẢ LẬP","1/3 (33.3%)","4.00/15","12.00/15","+8.00/15","chỉ có trước: 1","không đối chứng","Không kết luận quan hệ nhân quả"]:
            self.assertIn(term,value)
        self.assertNotIn("HS01",value)
        self.assertNotIn("HS02",value)
        self.assertIsNone(descriptive_text(inspect_cohort(cohort_template("synthetic","TEST01",3,REV),"synthetic","TEST01",3,REV)))

    def test_real_label_report_small_sample_guard(self):
        # Fixtures labeled as study exercise validation ONLY; no real records.
        for n in (1,4,5,40):
            data=fixture("study",n,{i:[i%4]*5 for i in range(2*n)})
            r=inspect_cohort(data,"study","DOT01",n,REV)
            content=descriptive_text(r)
            if n<5:self.assertIsNone(content)
            else:
                self.assertIn("chưa chứng thực độc lập",content)
                self.assertNotIn("HS01",content)
                self.assertNotIn("HS40",content)

if __name__=="__main__":unittest.main()
