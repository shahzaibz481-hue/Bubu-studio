"""Network guard for the AI-removal test (Phase 21). Imported first by tests/independence_scenarios.py.

BUBU_NETGUARD=ai       every connection to an AI service is refused (and counted)
BUBU_NETGUARD=offline  every connection that leaves this machine is refused (internet down)

Refused attempts are written to $BUBU_NETGUARD_LOG, so the test can prove the run never even TRIED an AI host.
"""
import os
import socket

AI_HOSTS = ("anthropic.com", "claude.ai", "openai.com", "chatgpt.com", "generativelanguage.googleapis.com",
            "aiplatform.googleapis.com", "groq.com", "mistral.ai", "cohere.ai", "replicate.com", "huggingface.co",
            "elevenlabs.io", "deepseek.com", "api.x.ai", "perplexity.ai", "together.xyz", "vidiq.com")
LOCAL = ("localhost", "127.0.0.1", "::1", "0.0.0.0")
MODE = os.environ.get("BUBU_NETGUARD", "")
LOG = os.environ.get("BUBU_NETGUARD_LOG")


def _note(kind, host):
    if LOG:
        with open(LOG, "a") as f:
            f.write(f"{kind}\t{host}\n")


def _check(host):
    h = str(host or "").lower()
    if any(h == a or h.endswith("." + a) or h.endswith(a) for a in AI_HOSTS):
        _note("ai", h)
        raise OSError(f"netguard: AI host blocked: {h}")
    if MODE == "offline" and h not in LOCAL and not h.startswith("127."):
        _note("net", h)
        raise OSError(f"netguard: offline (no route to {h})")


if MODE:
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        os.environ.pop(k, None)  # a proxy would hide the real host name from the guard
    _orig_gai = socket.getaddrinfo
    _orig_cc = socket.create_connection
    _orig_connect = socket.socket.connect
    _orig_connect_ex = socket.socket.connect_ex

    def getaddrinfo(host, *a, **k):
        _check(host)
        return _orig_gai(host, *a, **k)

    def create_connection(address, *a, **k):
        _check(address[0])
        return _orig_cc(address, *a, **k)

    def connect(self, address):
        if isinstance(address, tuple):
            _check(address[0])
        return _orig_connect(self, address)

    def connect_ex(self, address):
        if isinstance(address, tuple):
            _check(address[0])
        return _orig_connect_ex(self, address)

    socket.getaddrinfo = getaddrinfo
    socket.create_connection = create_connection
    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
