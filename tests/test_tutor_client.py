from types import SimpleNamespace

import anthropic

from tutor import client


class _FakeModels:
    def __init__(self, outcome):
        self.outcome = outcome

    def retrieve(self, model_id):
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def _patch(monkeypatch, outcome):
    monkeypatch.setattr(client.anthropic, "Anthropic", lambda **kw: SimpleNamespace(models=_FakeModels(outcome)))


def test_key_status_never_exposes_the_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-secret-value")
    status = client.key_status()
    assert status.detected and "secret" not in status.source
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    assert not client.key_status().detected


def test_model_id_env_override(monkeypatch):
    settings = {"model": {"model_id": "default-model"}}
    monkeypatch.delenv("MODEL_ID", raising=False)
    assert client.resolve_model_id(settings) == "default-model"
    monkeypatch.setenv("MODEL_ID", "other-model")
    assert client.resolve_model_id(settings) == "other-model"


def test_connection_success(monkeypatch):
    _patch(monkeypatch, SimpleNamespace(id="m-1", display_name="Model One"))
    result = client.check_connection("m-1")
    assert result.ok and "Model One" in result.message


def test_connection_auth_error(monkeypatch):
    response = SimpleNamespace(request=None, status_code=401, headers={})
    err = anthropic.AuthenticationError("bad", response=response, body=None)
    _patch(monkeypatch, err)
    result = client.check_connection("m")
    assert not result.ok and "401" in result.message


def test_connection_without_any_credentials(monkeypatch):
    _patch(monkeypatch, TypeError('"Could not resolve authentication method. Expected one of api_key"'))
    result = client.check_connection("m")
    assert not result.ok and "ant auth login" in result.message
