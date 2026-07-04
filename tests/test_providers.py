import json
from types import SimpleNamespace

import providers.factory as factory
import providers.openai_provider as openai_provider
from providers.openai_provider import OpenAIProvider
from providers.ollama_provider import OllamaProvider


class DummyChoice:
    def __init__(self, delta):
        self.delta = delta


class DummyEvent:
    def __init__(self, event_type, content):
        self.type = event_type
        self.choices = [DummyChoice({"content": content})]


class FakeProcess:
    def __init__(self, stdout_lines):
        self.stdin = SimpleNamespace(write=lambda _: None, close=lambda: None)
        self.stdout = iter(stdout_lines)
        self.stderr = SimpleNamespace(read=lambda: "")

    def wait(self):
        return 0


def test_get_provider_selects_openai(monkeypatch):
    monkeypatch.setattr(factory, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(openai_provider.openai, "api_key", "test-key")

    provider = factory.get_provider()

    assert isinstance(provider, OpenAIProvider)


def test_get_provider_selects_ollama(monkeypatch):
    monkeypatch.setattr(factory, "LLM_PROVIDER", "ollama")

    provider = factory.get_provider()

    assert isinstance(provider, OllamaProvider)


def test_openai_provider_streams(monkeypatch):
    def fake_create(model, messages, stream):
        return [DummyEvent("response", "Hello"), DummyEvent("response", " world")]

    monkeypatch.setattr(openai_provider.openai.ChatCompletion, "create", fake_create)
    monkeypatch.setattr(openai_provider.openai, "api_key", "test-key")

    provider = OpenAIProvider()
    assert list(provider.generate([{"role": "user", "content": "Say hi."}])) == ["Hello", " world"]


def test_ollama_provider_streams(monkeypatch):
    stdout_lines = [
        json.dumps({"type": "response.create", "response": {"content": "Hello"}}) + "\n",
        json.dumps({"type": "response.create", "response": {"content": " world"}}) + "\n",
    ]

    def fake_popen(*args, **kwargs):
        return FakeProcess(stdout_lines)

    monkeypatch.setattr("providers.ollama_provider.subprocess.Popen", fake_popen)

    provider = OllamaProvider()
    assert list(provider.generate([{"role": "user", "content": "Say hi."}])) == ["Hello", " world"]
