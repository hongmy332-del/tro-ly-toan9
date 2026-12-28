"""Bind Streamlit to the checked dialogue code after an incremental deploy.

The deployment label reads Git HEAD independently of Python's module cache.
Run the compatibility check once at module import, not once per learner turn.
"""
from importlib import reload
import sys

import circle_tutor


def _bind():
    if not hasattr(circle_tutor, "_ask_tutor"):
        # Pre-continuity process still serving an older public ask_tutor.
        # Refresh only the three changed dialogue helpers already in memory.
        # Unloaded helpers will be imported normally by circle_tutor.
        for name in ("tutor_chapter_v_hotfix", "tutor_quality_v62",
                     "de2_tangent_completion_v762"):
            if name in sys.modules:
                reload(sys.modules[name])
        reload(circle_tutor)
    return circle_tutor.ask_tutor, circle_tutor.next_self_practice


ask_tutor, next_self_practice = _bind()
