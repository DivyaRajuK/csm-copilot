"""Saved API keys, so you don't have to paste a key every time.

Keys are stored on your own computer, outside the repo, in
~/.config/csm-copilot/keys.json (readable only by you: file mode 600).
Nothing here is ever committed or sent anywhere except to the provider
the key belongs to.

Order of precedence when the app or CLI starts: a key already set in the
environment (e.g. GEMINI_API_KEY) wins; otherwise the saved key is used.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

# provider -> environment variable the SDK reads
ENV_VAR = {"claude": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY"}


def config_dir() -> Path:
    return Path(os.environ.get("CSM_COPILOT_CONFIG_DIR") or Path.home() / ".config" / "csm-copilot")


def keys_file() -> Path:
    return config_dir() / "keys.json"


def load_keys() -> dict[str, str]:
    try:
        data = json.loads(keys_file().read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    return {k: v for k, v in data.items() if k in ENV_VAR and isinstance(v, str) and v.strip()}


def _write(keys: dict[str, str]) -> None:
    path = keys_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(keys, f, indent=2)
    os.chmod(path, 0o600)


def save_key(provider: str, key: str) -> None:
    key = key.strip()
    if provider not in ENV_VAR:
        raise ValueError(f"Unknown provider '{provider}'")
    if not key:
        raise ValueError("The key is empty")
    keys = load_keys()
    keys[provider] = key
    _write(keys)
    os.environ[ENV_VAR[provider]] = key


def remove_key(provider: str) -> None:
    keys = load_keys()
    if provider in keys:
        saved = keys.pop(provider)
        _write(keys)
        if os.environ.get(ENV_VAR[provider]) == saved:
            del os.environ[ENV_VAR[provider]]


def apply_saved_keys() -> list[str]:
    """Put saved keys into the environment where none is set. Returns the providers it filled in."""
    filled = []
    for provider, key in load_keys().items():
        var = ENV_VAR[provider]
        if not os.environ.get(var) and not (provider == "gemini" and os.environ.get("GOOGLE_API_KEY")):
            os.environ[var] = key
            filled.append(provider)
    return filled


def mask(key: str) -> str:
    return f"…{key[-4:]}" if len(key) > 8 else "…"
