
import sys
import pytest

from types import SimpleNamespace

from services.llm_service import (
    create_gemini_model,
    LLMConfigurationError,
)


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    # Simulate Streamlit secrets without a configured API key.
    monkeypatch.setitem(
        sys.modules,
        "streamlit",
        SimpleNamespace(secrets={}),
    )

    with pytest.raises(LLMConfigurationError):
        create_gemini_model("test-model")


def test_missing_model_name(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    with pytest.raises(LLMConfigurationError):
        create_gemini_model("")


def test_model_creation(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    class FakeGeminiModel:
        def __init__(self, **kwargs):
            self.config = kwargs

    monkeypatch.setattr(
        "services.llm_service.ChatGoogleGenerativeAI",
        FakeGeminiModel,
    )

    model = create_gemini_model("test-model")

    assert model.config["model"] == "test-model"
    assert model.config["api_key"] == "test-key"
    assert model.config["temperature"] == 0.3
    assert model.config["max_retries"] == 2
