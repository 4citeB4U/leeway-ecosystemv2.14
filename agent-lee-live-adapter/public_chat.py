# LEX
# HEADER — WHO / WHAT / WHEN / WHERE / HOW / WHY
# Who: Lex (Codex)
# What: Bound the public conversation surface of the original Agent Lee carrier
# When: 2026-12-17, 09:00 CST check-in cycle
# Where: agent-lee-live-adapter/public_chat.py
# How: Explicit origin opt-in, bounded rate and concurrency, no owner grants
# Why: Let customers converse without exposing private operations
# Engineering Loop Maintained: INVESTIGATE → DIAGNOSE → PLAN → IMPLEMENT → TEST → VALIDATE → REPAIR → RETEST → VERIFY → EVIDENCE → CHECKPOINT → CONTINUE
# LeeWay Standards Upheld: Original carrier, scoped access, zero overwrite
"""Admission limits for the optional public, text-only conversation route."""
import os
import threading
import time
from collections import deque
from urllib.parse import urlsplit


def allowed_origin(origin, env=None):
    env = os.environ if env is None else env
    if env.get("LEEWAY_AGENT_LEE_PUBLIC_CHAT_ENABLED", "").lower() != "true":
        return False
    if not origin or origin == "null":
        return False
    try:
        parsed = urlsplit(origin)
        valid = (parsed.scheme == "https" and bool(parsed.hostname)
                 and not parsed.username and not parsed.password
                 and parsed.path == "" and not parsed.query and not parsed.fragment)
        local = (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1")
                 and not parsed.username and not parsed.password
                 and parsed.path == "" and not parsed.query and not parsed.fragment)
        if not (valid or local):
            return False
    except ValueError:
        return False
    origins = {part.strip() for part in env.get("LEEWAY_ALLOWED_ORIGINS", "").split(",")}
    return origin in origins


class PublicChatLimit:
    """Process-wide bounds complement the deployment's edge abuse controls."""
    def __init__(self, per_minute=30, concurrent=3, clock=time.monotonic):
        self.per_minute = max(1, min(int(per_minute), 300))
        self.concurrent = max(1, min(int(concurrent), 20))
        self.clock = clock
        self.lock = threading.Lock()
        self.requests = deque()
        self.active = 0

    def acquire(self):
        with self.lock:
            now = self.clock()
            while self.requests and self.requests[0] <= now - 60:
                self.requests.popleft()
            if self.active >= self.concurrent or len(self.requests) >= self.per_minute:
                return False
            self.requests.append(now)
            self.active += 1
            return True

    def release(self):
        with self.lock:
            if self.active <= 0:
                raise RuntimeError("PUBLIC_CHAT_LIMIT_UNBALANCED")
            self.active -= 1


def configured_limit():
    # Invalid configuration fails at startup, before accepting traffic.
    return PublicChatLimit(os.environ.get("LEEWAY_AGENT_LEE_PUBLIC_CHAT_RPM", "30"),
                           os.environ.get("LEEWAY_AGENT_LEE_PUBLIC_CHAT_CONCURRENCY", "3"))
