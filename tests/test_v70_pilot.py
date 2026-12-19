"""V7 pilot release checks: synthetic data only, no external API or storage."""
import csv
import io
import json
import unittest
from pathlib import Path
from research_data_v59 import (
    make_event, append_event, parse_events_csv, events_csv, summarize_events,
    LEGACY_EVENT_COLUMNS, LEGACY_EVENT_SCHEMA, EVENT_SCHEMA, new_rubric_row,
    RUBRIC_KEYS, paired_rubric_summary, paired_summary_csv,
)
from session_resume_v591 import save_session, load_session, ResumeError

ROOT=Path(__file__).resolve().parents[1]
def event(**kw):
    params=dict(study_code="HS01",session_key="abcdef123456",lesson="b14",turn=1,
        stage="exploring",source="Kiểm chứng",meta={},gemini_requested=False,revision="f0afe1a6")
    params.update(kw)
    return make_event(**params)

def session():
    return dict(id="synthetic",student_code="HS01",problem="Cho đường tròn (K; 5 cm).",
        selected_lesson="b13",related_lessons=["b13"],phase="S1",turns=1,
        lesson_completed=False,session_closed=False,learner_model={"pedagogy_state":{"stage":"exploring"}},
        messages=[{"role":"student","text":"Em chưa biết làm."}],
        research_enabled=True,test_sync=True,use_ai=True)

class PilotTests(unittest.TestCase):
    def test_revision_roundtrip_and_allowlist(self):
        for rev in ["f0afe1a6","a"*40,"unknown"]:
            with self.subTest(rev=rev):
                e=event(revision=rev)
                self.assertEqual(parse_events_csv(events_csv([e])),[e])
        for rev in ["=SUM(1,2)","HS01","",None,"https://example.com","AABBCCDD"]:
            with self.subTest(rev=rev),self.assertRaises(ValueError):
                event(revision=rev)
    def test_legacy_migration_no_invented_version(self):
        e=event()
        legacy={k:e[k] for k in LEGACY_EVENT_COLUMNS}
        legacy["schema"]=LEGACY_EVENT_SCHEMA
        s=io.StringIO()
        w=csv.DictWriter(s,fieldnames=LEGACY_EVENT_COLUMNS);w.writeheader();w.writerow(legacy)
        row=parse_events_csv(s.getvalue().encode())[0]
        self.assertEqual(row["revision"],"unknown")
        self.assertEqual(row["schema"],EVENT_SCHEMA)
        self.assertEqual(parse_events_csv(events_csv([row])),[row])
    def test_mixed_versions_and_duplicate_conflict(self):
        a=event();b=event(turn=2,revision="12345678")
        s=summarize_events([a,b,a])
        self.assertEqual(s["turns"],2)
        self.assertEqual(s["mixed_revision_sessions"],1)
        self.assertEqual(s["revision_counts"],{"f0afe1a6":1,"12345678":1})
        self.assertEqual(append_event([a],a),[a])
        with self.assertRaises(ValueError):append_event([a],event(revision="12345678"))
        with self.assertRaises(ValueError):event(meta={"lesson_completed":True,"session_closed":False})
    def test_exact_paired_totals_and_same_form_warning(self):
        rows=[]
        for i in range(1,7):
            rows.extend([new_rubric_row(f"HS{i:02d}","Trước","A",dict.fromkeys(RUBRIC_KEYS,0)),
                new_rubric_row(f"HS{i:02d}","Sau","A" if i==1 else "B",dict(zip(RUBRIC_KEYS,[1 if i==1 else 0,0,0,0,0])))])
        s=paired_rubric_summary(rows)
        self.assertEqual(s["matched_count"],6)
        self.assertAlmostEqual(s["total_after"],1/6)
        self.assertEqual(s["total_before"],0)
        self.assertEqual(s["same_form_pairs"],1)
        self.assertNotIn("HS01",paired_summary_csv(s).decode())
    def test_resume_malformed_types_rejected_without_crash(self):
        for k,v in [("selected_lesson",[]),("phase",{}),("related_lessons",[{}]),
                    ("messages",[{"role":[],"text":"x"}]),("learner_model",{"pedagogy_state":{"stage":[]}})]:
            with self.subTest(k=k):
                b=json.loads(save_session(session()));b["session"][k]=v
                with self.assertRaises(ResumeError):load_session(json.dumps(b).encode())
        for b in [b'{"version":1,"version":1}',b'{"version":NaN}',b'['*2000+b']'*2000]:
            with self.assertRaises(ResumeError):load_session(b)
        restored=load_session(save_session(session()))
        for flag in ("research_enabled","test_sync","use_ai"):self.assertFalse(restored[flag])
    def test_resume_nonfinite_and_bad_export(self):
        a=session();a["learner_model"]["number"]=float("inf")
        with self.assertRaises(ResumeError):save_session(a)
        b=save_session(session()).decode().replace('"turns":1','"turns":1,"highest_hint":1e999')
        with self.assertRaises(ResumeError):load_session(b.encode())
    def test_production_wiring(self):
        app=ROOT.joinpath("streamlit_app.py").read_text()
        self.assertIn('revision=revision_now if re.fullmatch',app)
        self.assertIn('test_consent and report_configured and not research_opt_in',app)
        self.assertIn('if ss.get("test_sync") and not ss.get("research_enabled"):',app)
        self.assertIn('disabled=not consent or ss.get("research_enabled", False)',app)
        self.assertIn('if not access_teacher():',app)

if __name__=="__main__":unittest.main()
