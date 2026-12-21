import pytest
from google.genai import errors

from app import ai
from app.config import settings


def test_ask_gemini_retries_then_uses_fallback(monkeypatch):
    calls = []

    def fake_generate(model, prompt, schema, timeout_ms):
        calls.append(model)
        if len(calls) < 3:
            raise errors.ServerError(503, {"error": {"message": "busy"}})
        return "{}"

    monkeypatch.setattr(ai, "_generate", fake_generate)
    monkeypatch.setattr(ai.time, "sleep", lambda _: None)
    monkeypatch.setattr(settings, "gemini_fallback_model", "backup-model")

    assert ai.ask_gemini("hi", ai.AIVerdict, attempts=3) == "{}"
    assert calls == [settings.gemini_model, settings.gemini_model, "backup-model"]


def test_evaluator_falls_back_when_budget_is_used_up(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "key")
    monkeypatch.setattr(ai, "ai_budget_available", lambda: False)
    monkeypatch.setattr(ai, "ask_gemini", lambda *a, **k: pytest.fail("Gemini was called"))

    assert ai.GeminiEvaluator().evaluate("a b", "b a").result == "needs_review"
    assert ai.GeminiEvaluator().evaluate_blank("A ___", "x", "y").result == "needs_review"