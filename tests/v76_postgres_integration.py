"""Run only on disposable synthetic CI PostgreSQL, never against school data."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import uuid
import os
import psycopg
from research_sync_v76 import *

def main():
    dsn = os.environ["V76_TEST_DSN"]
    assert "127.0.0.1" in dsn and "v76_ci" in dsn
    batch = "CI-" + uuid.uuid4().hex[:12].upper()
    cfg = Config(batch,"synthetic",40,dsn,"test-key"*5)
    with psycopg.connect(dsn) as con:
        con.execute(Path("sql/v76_research_sync.sql").read_text())
    def pupil(code):
        for task in TASKS:
            scope={"batch":batch,"kind":"synthetic","student_code":code,"task":task}
            key=uuid.uuid4().hex[:12]
            rows=[event_row(cfg,scope,key,t,"b13","concluded" if t==3 else "exploring",
                "Kiểm chứng",{"lesson_completed":t==3,"session_closed":t==3},True,"abcdef12") for t in (1,2,3)]
            assert len(save_rows(cfg,code,rows))==3
            assert len(save_rows(cfg,code,rows))==3
            try:
                save_rows(cfg,code,[{**rows[0],"hint_level":2}])
            except SyncError:
                pass
            else:
                raise AssertionError("Conflict not rejected")
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(pupil,cfg.codes))
    data=summarize(cfg,fetch_rows(cfg))
    assert (data["started"],data["both"],data["completed_pairs"],data["event_count"])==(40,40,80,240), data
    assert data["duplicate_pairs"]==0
    print("PostgreSQL: 40 synthetic pupils, 80 task pairs, 240 committed unique turns; duplicate retries and conflicts verified")

if __name__=="__main__":
    main()
