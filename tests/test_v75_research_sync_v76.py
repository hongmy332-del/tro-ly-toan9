import unittest
import uuid
import os
import ssl
import types
from unittest.mock import patch
import research_sync_v76 as sync
from research_sync_v76 import *

class ResearchSyncTests(unittest.TestCase):
    def setUp(self):
        self.cfg = Config("PILOT-TECH", "synthetic", 40, "not-used", "x"*40)
        self.scope = {"batch":self.cfg.batch,"kind":self.cfg.kind,"student_code":"HS01","task":"DE1"}
        self.key = "abcdef123456"

    def row(self, turn=1, scope=None, key=None, final=False):
        return event_row(self.cfg, scope or self.scope,key or self.key,turn,"b13",
                         "concluded" if final else "exploring","Kiểm chứng",
                         {"lesson_completed":final,"session_closed":final,
                          "hint_level":1,"raw_text":"not stored"},True,"abcdef12")

    def test_disabled_and_secrets(self):
        self.assertIsNone(config_from_secrets(lambda k:""))
        self.assertNotIn("not-used",repr(self.cfg))
        self.assertNotIn("x"*40,repr(self.cfg))

    def test_hosted_ca_configuration_and_cleanup(self):
        ca = ssl.DER_cert_to_PEM_cert(ssl.create_default_context().get_ca_certs(binary_form=True)[0])
        read = {"RESEARCH_SYNC_ENABLED":"true", "RESEARCH_SYNC_BATCH":"PILOT-TECH",
                "RESEARCH_SYNC_KIND":"synthetic", "RESEARCH_SYNC_N":"3",
                "RESEARCH_SYNC_DSN":"host=test.local sslmode=verify-full",
                "RESEARCH_SYNC_TOKEN_SECRET":"x"*40, "RESEARCH_SYNC_CA_PEM":ca}
        fake = types.ModuleType("psycopg")
        conninfo = types.ModuleType("psycopg.conninfo")
        conninfo.conninfo_to_dict = lambda d: {"sslmode":d.split("sslmode=")[1]}
        seen = []
        def connect(dsn, **kw):
            path = kw["sslrootcert"]
            seen.append(path)
            with open(path, encoding="ascii") as f:
                self.assertEqual(f.read(), ca)
            return object()
        fake.connect = connect
        with patch.dict("sys.modules", {"psycopg":fake,"psycopg.conninfo":conninfo}):
            cfg = config_from_secrets(read.get)
            self.assertNotIn("BEGIN CERTIFICATE",repr(cfg))
            sync._connect(cfg)
            self.assertFalse(os.path.exists(seen[-1]))
            def fail(*args, **kw):
                seen.append(kw["sslrootcert"])
                raise RuntimeError("test connection failure")
            fake.connect = fail
            with self.assertRaises(RuntimeError):
                sync._connect(cfg)
            self.assertFalse(os.path.exists(seen[-1]))
            read["RESEARCH_SYNC_CA_PEM"] = "not a certificate"
            with self.assertRaises(SyncError):
                config_from_secrets(read.get)
            read["RESEARCH_SYNC_CA_PEM"] = ""
            self.assertEqual(config_from_secrets(read.get).ca_pem,"")
            read["RESEARCH_SYNC_DSN"] = "host=test.local sslmode=require"
            with self.assertRaises(SyncError):
                config_from_secrets(read.get)

    def test_authorization(self):
        token=access_token(self.cfg,"HS01")
        self.assertTrue(authorized(self.cfg,"HS01",token))
        for wrong in ("", "é"*20, "x"*20, access_token(self.cfg,"HS02")):
            self.assertFalse(authorized(self.cfg,"HS01",wrong))
        self.assertFalse(authorized(self.cfg,"HS41",token))

    def test_failure_then_retry_and_completion(self):
        state=new_state(self.scope)
        state["pending"]=[self.row()]
        def fail(*a): raise SyncError("offline")
        self.assertFalse(flush_state(self.cfg,state,self.key,fail))
        self.assertEqual(len(state["pending"]),1)
        self.assertFalse(ready_to_advance(state,1,True))
        state["pending"]=merge_pending(self.cfg,"HS01",state["pending"],[self.row(2,final=True)])
        self.assertTrue(flush_state(self.cfg,state,self.key,lambda c,u,r:[row_key(x) for x in r]))
        self.assertTrue(ready_to_advance(state,2,True))
        self.assertFalse(ready_to_advance(state,2,False))

    def test_gap_missing_ack_and_duplicate(self):
        row=self.row()
        self.assertEqual(merge_pending(self.cfg,"HS01",[row],[row]),[row])
        with self.assertRaises(SyncError):
            merge_pending(self.cfg,"HS01",[row],[{**row,"hint_level":2}])
        state=new_state(self.scope)
        state["pending"]=[self.row(2,final=True)]
        self.assertFalse(flush_state(self.cfg,state,self.key,lambda c,u,r:[]))
        self.assertFalse(flush_state(self.cfg,state,self.key,lambda c,u,r:[row_key(x) for x in r]))
        self.assertFalse(ready_to_advance(state,2,True))

    def test_privacy_and_backup(self):
        row=self.row()
        self.assertEqual(set(row),set(FIELDS))
        self.assertNotIn("not stored",str(row))
        for bad in ({**row,"name":"HS"}, {**row,"lesson":[]}, {**row,"student_code":"HS41"},
                    {**row,"kind":"study"}, {**row,"completed":True}):
            with self.assertRaises(SyncError): validate_row(self.cfg,bad)
        data=signed_backup(self.cfg,"HS01",[row])
        self.assertEqual(load_signed_backup(self.cfg,"HS01",data),[row])
        with self.assertRaises(SyncError): load_signed_backup(self.cfg,"HS02",data)
        with self.assertRaises(SyncError): load_signed_backup(self.cfg,"HS01",data.replace(b"b13",b"b14"))

    def test_40_synthetic_students_two_tasks(self):
        rows=[]
        for code in self.cfg.codes:
            for task in TASKS:
                scope={**self.scope,"student_code":code,"task":task}
                key=uuid.uuid4().hex[:12]
                rows += [self.row(turn,scope,key,turn==3) for turn in (1,2,3)]
        data=summarize(self.cfg,rows)
        self.assertEqual((data["started"],data["both"],data["completed_pairs"],data["event_count"]),(40,40,80,240))
        self.assertEqual(data["duplicate_pairs"],0)
        other=self.row(1,{**self.scope,"task":"DE1"},key="111111111111")
        data=summarize(self.cfg,rows+[other])
        self.assertEqual(data["completed_pairs"],80)
        self.assertEqual(data["duplicate_pairs"],1)
        self.assertEqual(summarize(self.cfg,[self.row()])["completed_pairs"],0)
if __name__=="__main__": unittest.main()
