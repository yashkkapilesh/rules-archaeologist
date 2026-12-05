"""Optional bring-your-own-key rewrite of each rule sentence (``--llm``). Off by default.

What is sent: for each rule, its id, the templated English sentence and the code excerpt
it came from (at most 400 characters of the matching lines). File paths, comments, other
code and documentation are never sent. ``--llm-dry-run`` prints the exact payload.

The model may only reword. A rewrite is kept only if it keeps every number and quoted
code value of the original sentence; otherwise the deterministic sentence stays. Counts,
confidence and documentation status never change.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

from rules_archaeologist.models import Dig, Rule

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
TIMEOUT = 60
MAX_RULES = 200
Transport = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]
_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_QUOTED = re.compile(r"“([^”]*)”")

SYSTEM = (
    "You help business analysts document legacy systems. For each rule you get a templated "
    "English sentence and the code it came from. Rewrite the sentence as one clear business "
    "rule a non-programmer understands. Keep every number and every quoted value exactly as "
    "written. Do not add facts that are not in the code. Reply with ONLY JSON: "
    '{"rules": [{"id": "...", "text": "..."}]}'
)


class LLMError(RuntimeError):
    pass


def detect_provider(explicit: str | None = None) -> str | None:
    if explicit and explicit != "auto":
        return explicit
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("OLLAMA_HOST"):
        return "ollama"
    return None


def payload(d: Dig) -> list[dict[str, str]]:
    return [{"id": r.rid, "sentence": r.sentence, "code": r.code[:400]} for r in d.rules[:MAX_RULES]]


def build_prompt(d: Dig) -> str:
    return json.dumps({"rules": payload(d)}, ensure_ascii=False, indent=1)


def _check_url(url: str) -> None:
    u = urlparse(url)
    local = u.hostname in ("localhost", "127.0.0.1", "::1")
    if u.scheme != "https" and not (u.scheme == "http" and local):
        raise LLMError(f"refusing non-HTTPS endpoint {u.scheme}://{u.hostname} "
                       "(http is allowed for localhost only)")


def _http_post(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    _check_url(url)
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",  # noqa: S310
                                 headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310
            return json.loads(resp.read(5 * 1024 * 1024).decode("utf-8"))
    except Exception as exc:  # never echo headers (keys)
        raise LLMError(f"LLM request failed: {type(exc).__name__}") from None


def request(provider: str, model: str | None, prompt: str,
            transport: Transport | None = None) -> tuple[str, str]:
    post = transport or _http_post
    env_model = os.environ.get("RULES_ARCHAEOLOGIST_MODEL")
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        model = model or env_model or DEFAULT_ANTHROPIC_MODEL
        resp = post("https://api.anthropic.com/v1/messages",
                    {"x-api-key": key, "anthropic-version": "2023-06-01"},
                    {"model": model, "max_tokens": 8000, "system": SYSTEM,
                     "messages": [{"role": "user", "content": prompt}]})
        text = "".join(b.get("text", "") for b in resp.get("content", []) if isinstance(b, dict))
        return text, model
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise LLMError("OPENAI_API_KEY is not set")
        model = model or env_model or os.environ.get("OPENAI_MODEL")
        if not model:
            raise LLMError("set --model, RULES_ARCHAEOLOGIST_MODEL or OPENAI_MODEL for openai")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        resp = post(f"{base}/chat/completions", {"authorization": f"Bearer {key}"},
                    {"model": model, "temperature": 0,
                     "messages": [{"role": "system", "content": SYSTEM},
                                  {"role": "user", "content": prompt}]})
        return resp["choices"][0]["message"]["content"], model
    if provider == "ollama":
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        if "://" not in host:
            host = "http://" + host
        model = model or env_model or os.environ.get("OLLAMA_MODEL")
        if not model:
            raise LLMError("set --model, RULES_ARCHAEOLOGIST_MODEL or OLLAMA_MODEL for ollama")
        resp = post(f"{host}/api/chat", {},
                    {"model": model, "stream": False, "options": {"temperature": 0},
                     "messages": [{"role": "system", "content": SYSTEM},
                                  {"role": "user", "content": prompt}]})
        return resp["message"]["content"], model
    raise LLMError(f"unknown provider: {provider}")


def facts(text: str) -> tuple[list[str], list[str]]:
    """Numbers (thousands separators ignored) and quoted values a sentence must keep."""
    nums = sorted(n.replace(",", "") for n in _NUM.findall(_QUOTED.sub(" ", text)))
    return nums, sorted(_QUOTED.findall(text))


def valid_rewrite(rule: Rule, text: str) -> bool:
    if not isinstance(text, str) or not text.strip() or len(text) > 600:
        return False
    on, oq = facts(rule.sentence)
    nn = sorted(n.replace(",", "") for n in _NUM.findall(text))
    nq = _QUOTED.findall(text) + re.findall(r'"([^"]*)"', text)  # plain quotes are fine too
    return set(on) <= set(nn) and set(oq) <= set(nq)


def parse_reply(text: str) -> dict[str, str]:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return {}
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return {}
    rows = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return {}
    return {str(r.get("id")): str(r.get("text", "")) for r in rows if isinstance(r, dict)}


def rewrite(d: Dig, provider: str | None, model: str | None = None,
            transport: Transport | None = None) -> str:
    """Rewrite rule sentences in place. Returns a one-line note for the user."""
    provider = detect_provider(provider)
    if not provider:
        raise LLMError("--llm needs ANTHROPIC_API_KEY, OPENAI_API_KEY or OLLAMA_HOST")
    text, used = request(provider, model, build_prompt(d), transport)
    reply = parse_reply(text)
    kept = 0
    for r in d.rules[:MAX_RULES]:
        new = reply.get(r.rid, "")
        if valid_rewrite(r, new):
            r.rewritten = " ".join(new.split())
            kept += 1
    if kept:
        d.rewritten_by = f"{provider} ({used})"
    dropped = min(len(d.rules), MAX_RULES) - kept
    return (f"LLM rewrite ({provider}, {used}): {kept} sentences rewritten, {dropped} kept as "
            "templated (a rewrite must keep every number and quoted value).")
