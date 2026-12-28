"""CI-only Streamlit entrypoint with deterministic Gemini response (no API)."""
import json
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
os.environ["GEMINI_API_KEY"] = "synthetic-key-never-sent"
os.environ["ENABLE_GEMINI_FOR_STUDENTS"] = "true"
os.environ["RESEARCH_SYNC_ENABLED"] = "false"
os.environ["ALLOW_LEGACY_RAW_PILOT_STORAGE"] = "false"

import image_reader
from sgk_geometry_fixtures import USER_SYMMETRY_CASE, OCR_VISIBLE_REGION

def fake_read(data, api_key, model):
    image_reader.prepare_image(data)
    return image_reader.parse_image_response(json.dumps({
        "problem_text": USER_SYMMETRY_CASE,
        "diagram_description": OCR_VISIBLE_REGION,
        "uncertain_details": [],
        "image_quality": "rõ",
    }, ensure_ascii=False))

image_reader.read_math_image = fake_read
runpy.run_path(str(ROOT / "streamlit_app.py"), run_name="__main__")
