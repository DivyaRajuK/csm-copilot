import pytest


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    """Never read or write the real ~/.config/csm-copilot during tests."""
    monkeypatch.setenv("CSM_COPILOT_CONFIG_DIR", str(tmp_path / "csm-copilot-config"))
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "CSM_COPILOT_PROVIDER"):
        monkeypatch.delenv(k, raising=False)
    return tmp_path / "csm-copilot-config"
