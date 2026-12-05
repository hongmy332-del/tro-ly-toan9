"""Resilient Gemini model selection for the V5.5 trial.

A legacy model can produce HTTP 404 while the Gemini key remains valid.
Retry exactly ONCE, with a documented replacement, on 404 for that legacy
model. Do not silently switch models on authentication, quota or safety errors.
No API key is logged or stored by this helper.
"""
from __future__ import annotations

DEFAULT_MODEL = "gemini-3.5-flash-lite"
REPLACEMENTS_404 = {
    "gemini-2.5-flash": "gemini-3.5-flash-lite",
}


def generate_with_legacy_replacement(models, *, model: str | None,
                                     contents, config=None):
    """Return (response, actual_model, was_replaced).

    The user-visible Gemini model setting is respected unless the configured
    legacy model returns 404. Only the published legacy mapping is retried;
    a second error goes to the existing teacher-curated fallback.
    """
    selected = (model or "").strip() or DEFAULT_MODEL
    options = {"model": selected, "contents": contents}
    if config is not None:
        options["config"] = config
    try:
        return models.generate_content(**options), selected, False
    except Exception as error:
        code = getattr(error, "code", None)
        replacement = REPLACEMENTS_404.get(selected)
        if str(code) != "404" or not replacement:
            raise
        options["model"] = replacement
        return models.generate_content(**options), replacement, True
