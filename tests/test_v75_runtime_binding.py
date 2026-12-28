"""Run in a separate interpreter to keep the test runner's modules intact."""
from pathlib import Path
import subprocess
import sys
import unittest


class RuntimeBinding(unittest.TestCase):
    def test_cached_before_deploy_then_warm_rerun(self):
        example = """
import circle_tutor
import tutor_chapter_v_hotfix as hints
import tutor_quality_v62
import de2_tangent_completion_v762
from sgk_geometry_fixtures import USER_SYMMETRY_CASE
from unittest.mock import patch
del circle_tutor._ask_tutor
del hints.scaffold_pause
circle_tutor.ask_tutor = lambda *args: ('stale', '', {})
import tutor_runtime
step = 'Vì C đối xứng với A qua O nên OA=OC=R, nên C thuộc đường tròn (O)'
reply, source, meta = tutor_runtime.ask_tutor(
    USER_SYMMETRY_CASE, step, None, [dict(role='student', text=step)], 1, False)
assert 'đúng C thuộc (O)' in reply and 'OB' in reply, reply
assert not meta['lesson_completed']
with patch.object(tutor_runtime, 'reload', side_effect=AssertionError('warm reload')):
    assert tutor_runtime._bind()[0] is circle_tutor.ask_tutor
"""
        root = Path(__file__).resolve().parents[1]
        self.assertIn("from tutor_runtime import ask_tutor", (root/"streamlit_app.py").read_text())
        subprocess.run([sys.executable, "-c", "import sys;sys.path.append('tests')\n"+example],
                       cwd=root, check=True, timeout=35)
