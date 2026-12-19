import json

import pytest

from src import llm

FAKE_KEY = "fw_FAKE_SECRET_KEY_12345"


def _reply(content, prompt=10, completion=5, cached=0):
    return json.dumps({
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": prompt, "completion_tokens": completion,
                  "prompt_tokens_details": {"cached_tokens": cached}},
    })


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("FIREWORKS_API_KEY", f'"{FAKE_KEY}"')
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)


def test_cache_hit_skips_network(monkeypatch, tmp_path):
    calls = []

    def fake_send(url, headers, body, timeout):
        calls.append(body)
        return 200, _reply('{"ok": true}')

    monkeypatch.setattr(llm, "_send", fake_send)
    msgs = [{"role": "user", "content": "hi"}]
    first = llm.call_json(msgs, cache_dir=tmp_path)
    second = llm.call_json(msgs, cache_dir=tmp_path)
    assert len(calls) == 1
    assert first["cached"] is False and first["data"] == {"ok": True}
    assert second["cached"] is True and second["data"] == {"ok": True}
    assert first["usage"] == {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0}


def test_cache_salt_makes_independent_calls(monkeypatch, tmp_path):
    calls = []

    def fake_send(url, headers, body, timeout):
        calls.append(body)
        return 200, _reply('{"ok": true}')

    monkeypatch.setattr(llm, "_send", fake_send)
    msgs = [{"role": "user", "content": "hi"}]
    a = llm.call_json(msgs, cache_dir=tmp_path)
    b = llm.call_json(msgs, cache_dir=tmp_path, cache_salt="run1")
    c = llm.call_json(msgs, cache_dir=tmp_path, cache_salt="run2")
    d = llm.call_json(msgs, cache_dir=tmp_path, cache_salt="run1")
    assert len(calls) == 3
    assert a["cached"] is False and b["cached"] is False and c["cached"] is False
    assert d["cached"] is True


def test_retries_429_then_succeeds(monkeypatch, tmp_path):
    sleeps = []
    monkeypatch.setattr(llm.time, "sleep", lambda s: sleeps.append(s))
    attempts = []

    def fake_send(url, headers, body, timeout):
        attempts.append(1)
        if len(attempts) <= 2:
            return 429, '{"error": "rate limited"}'
        return 200, _reply('{"ok": true}')

    monkeypatch.setattr(llm, "_send", fake_send)
    res = llm.call_json([{"role": "user", "content": "hi"}], cache_dir=tmp_path)
    assert res["data"] == {"ok": True}
    assert len(attempts) == 3
    assert 1.0 <= sleeps[0] <= 1.25 and 2.0 <= sleeps[1] <= 2.25


def test_401_raises_without_leaking_key(monkeypatch, tmp_path):
    def fake_send(url, headers, body, timeout):
        return 401, f'{{"error": "invalid key {FAKE_KEY}"}}'

    monkeypatch.setattr(llm, "_send", fake_send)
    with pytest.raises(llm.LLMError) as exc:
        llm.call_json([{"role": "user", "content": "hi"}], cache_dir=tmp_path)
    assert "401" in str(exc.value)
    assert FAKE_KEY not in str(exc.value)


def test_fenced_json_parsed(monkeypatch, tmp_path):
    def fake_send(url, headers, body, timeout):
        return 200, _reply('```json\n{"answer": 42}\n```')

    monkeypatch.setattr(llm, "_send", fake_send)
    res = llm.call_json([{"role": "user", "content": "hi"}], cache_dir=tmp_path)
    assert res["data"] == {"answer": 42}


def test_run_parallel_order_and_errors():
    def fn(x):
        if x == 2:
            raise ValueError("boom")
        return x * 10

    out = llm.run_parallel(fn, [1, 2, 3, 4], max_workers=3)
    assert out[0] == 10 and out[2] == 30 and out[3] == 40
    assert isinstance(out[1], ValueError)
