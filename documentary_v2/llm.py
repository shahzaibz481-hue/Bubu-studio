"""A free, open-weight writer that runs on the same machine (llama.cpp + Gemma 4 12B). No key, no account.

Every answer is kept under the hash of its question, so a script that did not fit into one run (GitHub stops a job after
six hours) goes on where it stopped. The program and the model are also kept as a release of this repository, in case
their own download pages disappear.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path
from typing import Any

MODEL = "https://huggingface.co/unsloth/gemma-4-12B-it-qat-GGUF/resolve/main/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf"
HOME = Path(os.environ.get("DOCV2_LLM_HOME", "/tmp/docv2-llm"))
URL = "http://127.0.0.1:8080"
ANSWERS = HOME / "answers"
PROGRAM = "https://github.com/shahzaibz481-hue/Bubu-studio/releases/download/doc-v2-writer-tools/llama.tgz"
SPARE_COPY = "doc-v2-writer-tools"      # release with llama.tgz and model.gguf in parts of less than 2 GB


SMALL = {"LLAMA_ARG_LOAD_MODE": "none", "LLAMA_ARG_MMAP": "0", "LLAMA_ARG_CACHE_RAM": "3072"}      # given as settings, not as options: a version that does not know one goes on without it


class OutOfTime(Exception):
    """The run is nearly over; what is written so far is kept for the next one."""


def _get(url: str, out: Path) -> None:
    subprocess.run(["curl", "-fsSL", "--retry", "5", "--retry-all-errors", "-C", "-", "-o", str(out), url], check=True)


def _get_tool(find_url: Any, out: Path) -> None:
    """From its own home, or else from this repository's copy."""
    try: _get(find_url(), out); return
    except (OSError, StopIteration, ValueError, KeyError, subprocess.CalledProcessError) as exc: print(f"[writer] {out.name} is not at its usual address ({exc!r}); using our own copy")
    from documentary_v2 import standards as S
    folder = HOME / "copy"; subprocess.run(["gh", "release", "download", SPARE_COPY, "--repo", S.REPO, "--pattern", f"{out.name}*", "--dir", str(folder), "--clobber"], check=True)
    with out.open("wb") as fh:
        for part in sorted(folder.glob(f"{out.name}*")): fh.write(part.read_bytes()); part.unlink()


def _server_binary() -> Path:
    folder = HOME / "bin"; found = list(folder.rglob("llama-server"))
    if found: return found[0]
    if platform.machine() != "x86_64": raise RuntimeError("the local writer needs an x86-64 machine")
    folder.mkdir(parents=True, exist_ok=True); _get_tool(lambda: PROGRAM, HOME / "llama.tgz")          # the version that was tried with this studio; a newer one may have other options
    with tarfile.open(HOME / "llama.tgz") as t: t.extractall(folder, filter="data")
    return next(iter(folder.rglob("llama-server")))


class Writer:
    """`with Writer() as w: w.json(prompt, schema)`. After `until` (time.time()) no new answer is started."""

    def __init__(self, until: float | None = None) -> None: self.until = until

    def __enter__(self) -> "Writer":
        exe = _server_binary(); model = HOME / "model.gguf"
        if not (HOME / "model.ok").exists(): _get_tool(lambda: MODEL, model); (HOME / "model.ok").touch()
        # Without `SMALL` the program holds the model twice and up to 8 GB of old questions: more than GitHub's machine has, and the machine was lost.
        self.proc = subprocess.Popen([str(exe), "-m", str(model), "-c", "8192", "-np", "1", "--jinja", "--reasoning-budget", "0", "-t", str(os.cpu_count() or 4), "--port", "8080"], stdout=subprocess.DEVNULL, stderr=(HOME / "server.log").open("w"), env={**os.environ, "LD_LIBRARY_PATH": str(exe.parent), **SMALL})
        for _ in range(150):
            try: urllib.request.urlopen(URL + "/health", timeout=3); return self
            except OSError:
                if self.proc.poll() is not None: break
                time.sleep(2)
        self.__exit__(); raise RuntimeError("local writer did not start: " + (HOME / "server.log").read_text()[-600:])

    def __exit__(self, *_: Any) -> None:
        self.proc.terminate()
        try: self.proc.wait(20)
        except subprocess.TimeoutExpired: self.proc.kill()

    def json(self, prompt: str, schema: dict[str, Any], *, temperature: float = .4, max_tokens: int = 2200) -> Any:
        """One answer that is guaranteed to follow `schema`."""
        body = {"messages": [{"role": "user", "content": prompt}], "temperature": temperature, "max_tokens": max_tokens, "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}}; last = ""; kept = ANSWERS / (hashlib.sha256(json.dumps([MODEL, body], sort_keys=True).encode()).hexdigest() + ".json")
        if kept.exists(): kept.touch(); return json.loads(kept.read_text(encoding="utf-8"))
        if self.until and time.time() > self.until: raise OutOfTime
        for attempt in range(3):
            body["seed"] = 7 + attempt; body["max_tokens"] = int(max_tokens * (1 + .5 * attempt))          # an answer that was cut off needs more room
            try:
                with urllib.request.urlopen(urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=2400) as r: answer = json.loads(json.load(r)["choices"][0]["message"]["content"])
                ANSWERS.mkdir(parents=True, exist_ok=True); kept.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8"); return answer
            except (OSError, ValueError, KeyError) as exc:
                last = repr(exc) + (exc.read().decode()[:300] if hasattr(exc, "read") else "")
        raise RuntimeError(f"local writer gave no usable answer: {last}")
