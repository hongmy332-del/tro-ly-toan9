"""Reproducible, machine-readable technical evidence. Never reads student data."""
import hashlib
import json
import os
import platform
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
from test_v75_quality_geometry import cases

PROTECTED=("pedagogical_controller.py","geometry_constraints_v63.py","geometry_plan_v61.py",
           "geometry_extended_v61.py","geometry_practice_v758.py","geometry_geogebra_v60.py","geometry_diagram_v57.py",
           "research_protocol_v71.py","research_data_v59.py","session_resume_v591.py",
           "browser_autosave_v592.js","chapter_v_knowledge_v56.json","circle_curriculum.py")

def main():
    suite=unittest.defaultTestLoader.discover(str(ROOT/"tests"),pattern="test_v75*.py")
    runner=unittest.TextTestRunner(verbosity=2)
    result=runner.run(suite)
    revision=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,text=True,capture_output=True,check=False).stdout.strip() or "unknown"
    count=sum(1 for _ in cases())
    report={
        "schema":"khkt_technical_v75_v1","dataset_kind":"synthetic_technical_only",
        "revision":revision,"python":platform.python_version(),
        "tests_run":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),
        "passed":result.wasSuccessful() and not result.skipped,
        "planned_numeric_cases":count,"planned_tutor_turns":4*count,
        "scope":"Offline deterministic tutor, mocked AI format guard, independent geometry oracles, actual Streamlit flow and cohort preparation/report.",
        "limitations":["No real Gemini or external GeoGebra call","Not a claim of all textbook problems",
                       "No student data, no empirical learning outcome, no validation of consent or equivalence"],
        "protected_sha256":{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in PROTECTED},
        "failed_tests":[str(test) for test,_ in result.failures+result.errors],
    }
    path=Path(os.environ.get("V75_EVIDENCE_PATH","/tmp/v75-technical-evidence.json"))
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return 0 if report["passed"] else 1

if __name__=="__main__":raise SystemExit(main())
