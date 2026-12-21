import unittest

from lesson_handoff_v761 import handoff_mode, fallback_backup, backup_confirmed
from research_sync_v76 import Config, new_state
from research_data_v59 import make_event, parse_events_csv
from session_resume_v591 import load_session, ResumeError

class SafeHandoffTests(unittest.TestCase):
    def setUp(self):
        self.cfg = Config("PILOT-TECH", "synthetic", 40, "unused", "a"*40)
        self.scope = {"batch":"PILOT-TECH","kind":"synthetic","student_code":"HS02","task":"DE1"}
        self.ss = {"id":"sample-session", "student_code":"HS02",
                   "problem":"Cho hai điểm X, Y cách I 5 cm, chứng minh cùng thuộc đường tròn.",
                   "selected_lesson":"b13", "phase":"S1", "turns":2,
                   "lesson_completed":True, "session_closed":True,
                   "learner_model":{}, "messages":[{"role":"student","text":"IX=IY=5 cm"},{"role":"assistant","text":"Kiểm chứng hoàn thành"}],
                   "research_session_key":"abcdef123456"}

    def test_acknowledgement_scope_and_pending(self):
        self.assertEqual(handoff_mode(self.ss, None),"backup")
        self.ss["v76_sync"] = new_state(self.scope)
        self.assertEqual(handoff_mode(self.ss,self.cfg),"blocked")
        state=self.ss["v76_sync"]
        state.update(status="saved",acked_turn=2)
        self.assertEqual(handoff_mode(self.ss,self.cfg),"central")
        self.assertEqual(handoff_mode(self.ss,None),"blocked")
        state["pending"]=[{"unsent":True}]
        self.assertEqual(handoff_mode(self.ss,self.cfg),"blocked")
        state["pending"]=[]
        state["invalid"]=True
        self.assertEqual(handoff_mode(self.ss,self.cfg),"blocked")

    def test_incomplete_or_stale_ack_blocks_transition(self):
        state=new_state(self.scope)
        self.ss["v76_sync"]=state
        state.update(status="saved",acked_turn=1)
        self.assertEqual(handoff_mode(self.ss,self.cfg),"blocked")
        state.update(status="pending",acked_turn=2)
        self.assertEqual(handoff_mode(self.ss,self.cfg),"blocked")

    def test_local_no_metrics_keeps_portable_session_not_fake_csv(self):
        data, name, mime = fallback_backup(self.ss)
        self.assertEqual(mime,"application/json")
        restored=load_session(data)
        self.assertTrue(restored["lesson_completed"])
        self.assertEqual(restored["turns"],2)
        self.assertIn("HS02",name)

    def test_full_consent_metadata_preferred_versus_partial(self):
        self.ss["research_enabled"]=True
        self.ss["research_events"]=[
            make_event(study_code="HS02",session_key="abcdef123456",lesson="b13",turn=i,
                       stage="concluded" if i==2 else "exploring",source="Kiểm chứng",
                       meta={"lesson_completed":i==2,"session_closed":i==2},
                       gemini_requested=False,revision="abcdef12")
            for i in (1,2)]
        data,name,mime=fallback_backup(self.ss)
        self.assertEqual(mime,"text/csv")
        self.assertEqual(len(parse_events_csv(data)),2)
        self.assertNotIn(self.ss["messages"][0]["text"].encode(),data)
        self.ss["research_events"].pop()
        self.assertEqual(fallback_backup(self.ss)[2],"application/json")

    def test_backup_confirmation_is_snapshot_bound(self):
        old="session:hash1"; current="session:hash2"
        self.assertFalse(backup_confirmed(current,None,True))
        self.assertFalse(backup_confirmed(current,old,True))
        self.assertFalse(backup_confirmed(current,current,False))
        self.assertTrue(backup_confirmed(current,current,True))

    def test_no_empty_session_false_ack(self):
        self.ss["turns"]=0
        self.assertEqual(handoff_mode(self.ss,None),"empty")

if __name__ == "__main__":
    unittest.main()
