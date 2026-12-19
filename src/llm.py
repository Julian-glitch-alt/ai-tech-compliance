"""Tiny Fireworks (OpenAI-compatible) JSON chat client. Stdlib + python-dotenv only."""
import hashlib
import json
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "accounts/fireworks/models/deepseek-v4p1-flash-1214"
DEFAULT_BASE_URL = "https://api.fireworks.ai/inference/v1"
TIMEOUT = 180
BACKOFF = (1.0, 2.0, 4.0)
USAGE = {"prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0, "calls": 0, "cache_hits": 0}
_LOCK = threading.Lock()


class LLMError(Exception):
    pass


def _api_key():
    return os.environ.get("FIREWORKS_API_KEY", "").strip().strip('"').strip("'").strip()


def _model(model):
    return (model or os.environ.get("FIREWORKS_MODEL", "")).strip() or DEFAULT_MODEL


def _endpoint():
    base = os.environ.get("FIREWORKS_BASE_URL", "").strip() or DEFAULT_BASE_URL
    return base.rstrip("/") + "/chat/completions"


def _send(url, headers, body, timeout):
    """POST raw bytes; return (status, text). HTTP errors come back as status, not raised."""
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def _parse_json(content):
    text = (content or "").strip()
    m = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", text, re.S)
    if m:
        text = m.group(1).strip()
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


def _usage(raw):
    raw = raw or {}
    return {
        "prompt_tokens": int(raw.get("prompt_tokens", 0) or 0),
        "completion_tokens": int(raw.get("completion_tokens", 0) or 0),
        "cached_tokens": int((raw.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0),
    }


def _bump(usage=None, **deltas):
    with _LOCK:
        for k in ("calls", "cache_hits"):
            USAGE[k] += deltas.get(k, 0)
        if usage:
            for k in ("prompt_tokens", "completion_tokens", "cached_tokens"):
                USAGE[k] += usage[k]


def call_json(messages, *, model=None, reasoning_effort="high", max_tokens=8000,
              temperature=0.0, cache=True, cache_dir="runs/cache", cache_salt=""):
    model = _model(model)
    key_parts = {
        "model": model, "messages": messages, "reasoning_effort": reasoning_effort,
        "max_tokens": max_tokens, "temperature": temperature}
    if cache_salt:
        key_parts["cache_salt"] = cache_salt
    key = hashlib.sha256(json.dumps(key_parts, sort_keys=True).encode()).hexdigest()
    cache_path = Path(cache_dir) / f"{key}.json"
    if cache and cache_path.exists():
        result = json.loads(cache_path.read_text(encoding="utf-8"))
        result["cached"] = True
        _bump(calls=1, cache_hits=1)
        return result

    api_key = _api_key()
    if not api_key:
        raise LLMError("FIREWORKS_API_KEY is not set")
    payload = {"model": model, "messages": messages, "response_format": {"type": "json_object"},
               "reasoning_effort": reasoning_effort, "max_tokens": max_tokens, "temperature": temperature}
    body = json.dumps(payload).encode("utf-8")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    url = _endpoint()
    last, started = None, time.time()
    for attempt in range(len(BACKOFF) + 1):
        if attempt:
            time.sleep(BACKOFF[attempt - 1] + random.uniform(0, 0.25))
        try:
            status, text = _send(url, headers, body, TIMEOUT)
        except Exception as e:  # timeouts / connection errors are retryable
            last = f"{type(e).__name__}: {e}"
            continue
        if 400 <= status < 500 and status != 429:
            raise LLMError(f"HTTP {status} from {url}: {text.replace(api_key, '***')[:300]}")
        if status != 200:
            last = f"HTTP {status}: {text.replace(api_key, '***')[:300]}"
            continue
        try:
            reply = json.loads(text)
            data = _parse_json(reply["choices"][0]["message"].get("content"))
        except Exception as e:
            last = f"bad JSON content: {e}"
            continue
        usage = _usage(reply.get("usage"))
        result = {"data": data, "usage": usage, "model": model, "cached": False,
                  "seconds": round(time.time() - started, 3)}
        _bump(usage=usage, calls=1)
        if cache:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return result
    raise LLMError(f"gave up after {len(BACKOFF) + 1} attempts: {last}")


# Per-million-token prices (input, cached input, output) from `nexus model list --json`.
PRICES = {
    "accounts/fireworks/models/deepseek-v4p1-flash-1214": (0.15, 0.003, 0.60),
    "accounts/fireworks/models/glm-5p3-flash": (0.15, 0.03, 0.50),
    "accounts/fireworks/models/minimax-m4": (0.80, 0.05, 3.10),
    "accounts/fireworks/models/kimi-k3p1-pro": (2.00, 0.20, 10.00),
}


def estimate_cost(usage, in_per_m=0.15, cached_in_per_m=0.003, out_per_m=0.60, model=None):
    if model in PRICES:
        in_per_m, cached_in_per_m, out_per_m = PRICES[model]
    prompt = usage.get("prompt_tokens", 0) or 0
    cached = min(usage.get("cached_tokens", 0) or 0, prompt)
    out = usage.get("completion_tokens", 0) or 0
    return ((prompt - cached) * in_per_m + cached * cached_in_per_m + out * out_per_m) / 1_000_000


def run_parallel(fn, items, max_workers=6):
    """Map fn over items; results keep input order, failures come back as Exception objects."""
    def safe(item):
        try:
            return fn(item)
        except Exception as e:
            return e
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(safe, items))
