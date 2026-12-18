"""Turn an AI provider's exception into something a CSM can act on."""

from __future__ import annotations

REQUEST_TIMEOUT_S = 180


def explain_error(e: Exception, engine_label: str, hosted: bool, timeout_s: int = REQUEST_TIMEOUT_S) -> dict:
    """Return {"hint": what to do, "detail": the raw error, trimmed}."""
    raw = f"{type(e).__name__}: {e}"
    text = raw.lower()
    code = getattr(e, "status_code", None) or getattr(e, "code", None) or getattr(e, "status", None)
    if code in (401, 403) or "api key not valid" in text or "invalid api key" in text or "authentication" in text or "permission" in text:
        fix = "Click Forget key and paste a new one." if hosted else "Remove it under Settings and save a new one."
        hint = f"The {engine_label} API key was rejected. {fix}"
    elif code == 429 or "resource_exhausted" in text or "rate limit" in text or "quota" in text:
        hint = (f"{engine_label} rate limit or quota reached. Free-tier keys allow only a few requests per minute; "
                "wait a minute and try again, or switch engines.")
    elif code == 404 or "not found" in text:
        hint = f"The {engine_label} model wasn't found for this key. Check the model name or your account's access."
    elif "timeout" in text or "timed out" in text or "deadline" in text:
        hint = f"{engine_label} didn't answer within {timeout_s} seconds. Try again, or pick Fast answer depth."
    elif code in (500, 502, 503) or "unavailable" in text or "overloaded" in text:
        hint = f"{engine_label} is temporarily overloaded. Try again in a moment, or switch engines."
    else:
        hint = "The request failed. The details below say why."
    return {"hint": hint, "detail": raw[:600]}
