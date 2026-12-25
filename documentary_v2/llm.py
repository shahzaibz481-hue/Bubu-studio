"""A free, open-weight writer that runs on the same machine (llama.cpp + Gemma 4 12B). No key, no account."""
from __future__ import annotations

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


def _get(url: str, out: Path) -> None:
    subprocess.run(["curl", "-fsSL", "--retry", "5", "--retry-all-errors", "-C", "-", "-o", str(out), url], check=True)


def _server_binary() -> Path:
    folder = HOME / "bin"; found = list(folder.rglob("llama-server"))
    if found: return found[0]
    if platform.machine() != "x86_64": raise RuntimeError("the local writer needs an x86-64 machine")
    q = urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=8", headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}"} if os.environ.get("GH_TOKEN") else {})
    with urllib.request.urlopen(q, timeout=60) as r: rel = json.load(r)
    link = next(a["browser_download_url"] for x in rel for a in x["assets"] if a["name"].endswith("bin-ubuntu-x64.tar.gz"))
    folder.mkdir(parents=True, exist_ok=True); _get(link, HOME / "llama.tgz")
    with tarfile.open(HOME / "llama.tgz") as t: t.extractall(folder, filter="data")
    return next(iter(folder.rglob("llama-server")))


class Writer:
    """`with Writer() as w: w.json(prompt, schema)`"""

    def __enter__(self) -> "Writer":
        exe = _server_binary(); model = HOME / "model.gguf"
        if not (HOME / "model.ok").exists(): _get(MODEL, model); (HOME / "model.ok").touch()
        self.proc = subprocess.Popen([str(exe), "-m", str(model), "-c", "8192", "-np", "1", "--jinja", "--reasoning-budget", "0", "-t", str(os.cpu_count() or 4), "--port", "8080"], stdout=subprocess.DEVNULL, stderr=(HOME / "server.log").open("w"), env={**os.environ, "LD_LIBRARY_PATH": str(exe.parent)})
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
        body = {"messages": [{"role": "user", "content": prompt}], "temperature": temperature, "max_tokens": max_tokens, "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}}; last = ""
        for attempt in range(3):
            body["seed"] = 7 + attempt
            try:
                with urllib.request.urlopen(urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=2400) as r: return json.loads(json.load(r)["choices"][0]["message"]["content"])
            except (OSError, ValueError, KeyError) as exc:
                last = repr(exc) + (exc.read().decode()[:300] if hasattr(exc, "read") else "")
        raise RuntimeError(f"local writer gave no usable answer: {last}")
