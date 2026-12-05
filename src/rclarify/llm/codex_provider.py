"""Chat-completion shim that answers each call through the local Codex CLI (`codex exec`).

There is no OpenAI API key on this machine, so ClarifyBench's OpenAI-compatible
provider cannot run. This module gives the same interface (``generate_text`` /
``generate_json``) backed by ``codex exec``:

* each chat call becomes one non-interactive, ephemeral, read-only ``codex exec``
  run in an empty scratch directory, with the messages flattened into one prompt;
* responses are cached on disk by (model, effort, messages), so re-runs and shared
  prefixes across conditions cost nothing (``experiments/results/llm_cache/``,
  gitignored);
* a process-wide call budget is enforced (``CodexBudgetExceeded``), and the
  ChatGPT-plan usage limit is detected and raised (``CodexUsageLimit``) so a pilot
  stops cleanly instead of recording empty replies.

Sampling temperature cannot be set through ``codex exec`` and is ignored (recorded
in the cache entry for transparency).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO = Path(__file__).resolve().parents[3]
DEFAULT_CACHE = REPO / "experiments" / "results" / "llm_cache"
DEFAULT_CODEX = Path(
    r"C:\Program Files\WindowsApps\OpenAI.Codex_26.1120.6357.0_x64__2p2nqsd0c76g0\app\resources\codex.exe"
)

PREAMBLE = (
    "You are being used as a plain chat-completion API inside an evaluation harness. "
    "Do not run commands, do not read or write files, and do not use tools. "
    "Reply with only the assistant message that should follow the conversation below, "
    "with no preamble or commentary.\n\n"
)


class CodexUsageLimit(RuntimeError):
    """The Codex/ChatGPT plan usage limit was hit."""


class CodexBudgetExceeded(RuntimeError):
    """This process used up its allowed number of live Codex calls."""


class CodexBudget:
    """Shared live-call counter across all CodexChat instances in a process."""

    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        self.used = 0
        self.cache_hits = 0
        self.by_model: Dict[str, int] = {}
        self._lock = threading.Lock()

    def take(self, model: str) -> None:
        with self._lock:
            if self.used >= self.max_calls:
                raise CodexBudgetExceeded(f"live Codex call budget of {self.max_calls} used up")
            self.used += 1
            self.by_model[model] = self.by_model.get(model, 0) + 1

    def summary(self) -> Dict[str, Any]:
        return {"live_calls": self.used, "cache_hits": self.cache_hits, "by_model": dict(self.by_model),
                "max_calls": self.max_calls}


def _flatten(messages: List[Dict[str, str]]) -> str:
    parts = [PREAMBLE]
    for m in messages:
        parts.append(f"[{m.get('role', 'user').upper()}]\n{m.get('content', '')}\n")
    parts.append("[ASSISTANT]\n")
    return "\n".join(parts)


@dataclass
class CodexChat:
    model: str
    effort: str = "low"
    budget: Optional[CodexBudget] = None
    cache_dir: Path = DEFAULT_CACHE
    codex_bin: Path = field(default_factory=lambda: Path(os.environ.get("CODEX_BIN", str(DEFAULT_CODEX))))
    timeout_s: int = 600
    use_cache: bool = True

    def _key(self, messages: List[Dict[str, str]]) -> str:
        blob = json.dumps({"model": self.model, "effort": self.effort, "messages": messages},
                          sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def chat(self, messages: List[Dict[str, str]], temperature: Optional[float] = None) -> str:
        key = self._key(messages)
        path = Path(self.cache_dir) / f"{key}.json"
        if self.use_cache and path.exists():
            if self.budget is not None:
                self.budget.cache_hits += 1
            return json.loads(path.read_text(encoding="utf-8"))["response"]
        if self.budget is not None:
            self.budget.take(self.model)
        text = self._run(_flatten(messages))
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": self.model, "effort": self.effort, "temperature_ignored": temperature,
                                    "messages": messages, "response": text, "time": time.time()},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        return text

    def _run(self, prompt: str) -> str:
        with tempfile.TemporaryDirectory(prefix="codex_chat_") as tmp:
            out = Path(tmp) / "last.txt"
            cmd = [str(self.codex_bin), "exec", "-m", self.model, "-c", f"model_reasoning_effort={self.effort}",
                   "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
                   "-C", tmp, "-o", str(out), "-"]
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=self.timeout_s)
            log = (proc.stdout or "") + (proc.stderr or "")
            if "usage limit" in log.lower():
                raise CodexUsageLimit(log.strip().splitlines()[-1] if log.strip() else "usage limit")
            text = out.read_text(encoding="utf-8").strip() if out.exists() else ""
            if proc.returncode != 0 and not text:
                raise RuntimeError(f"codex exec failed ({proc.returncode}): {log[-800:]}")
            return text


def make_clarifybench_provider(chat: CodexChat):
    """Return an instance of ClarifyBench's ``LLMProvider`` backed by ``chat``.

    ClarifyBench must be importable (``external/ClarifyBench`` on sys.path).
    """
    from llm.provider import LLMProvider  # ClarifyBench's base class

    class CodexProvider(LLMProvider):
        def __init__(self):
            self.chat = chat
            self.model_name = chat.model

        def generate_text(self, prompt: str, max_tokens: int = None, temperature: float = None) -> str:
            return self.chat.chat([{"role": "user", "content": prompt}], temperature).strip()

        def generate_json(self, prompt: str, response_model: Dict[str, Any], max_tokens: int = None,
                          temperature: float = None) -> Dict[str, Any]:
            system = ("You are a helpful assistant that always responds with valid JSON.\n"
                      "Your responses must be properly formatted JSON objects only, with no additional text.")
            text = self.chat.chat([{"role": "system", "content": system},
                                   {"role": "user", "content": self.enhance_json_prompt(prompt, response_model)}],
                                  temperature)
            return self.safe_parse_json(text, default={})

    return CodexProvider()
