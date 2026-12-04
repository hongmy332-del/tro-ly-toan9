"""Show a short, read-only deployment revision for troubleshooting.

The revision is refreshed from the checked-out Git commit each time the UI renders.
This intentionally avoids a stale cached commit after Streamlit hot-deploy. Secrets, API keys,
student data and full server paths are never displayed.
"""
from pathlib import Path
import re
import subprocess


def deployed_revision() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short=8", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            check=False,
            timeout=2,
        )
        candidate = result.stdout.strip()
        if result.returncode == 0 and re.fullmatch(r"[0-9a-fA-F]{7,12}", candidate):
            return candidate.lower()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return "chưa xác định"
