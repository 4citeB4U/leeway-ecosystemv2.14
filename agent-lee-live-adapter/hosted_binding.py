# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.HOSTED_BINDING
# TAG: LEEWAY.AGENT_LEE.HOSTED_BINDING_VERIFIER.V1
# 5WH:
# WHAT = Fail-closed verifier for authorized hosted LeeWay service bindings used by Agent Lee.
# WHY = 24/7 directive: an authenticated MCP endpoint alone is not a live intelligence or voice pipeline; no primary-PC fallback.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards.
# WHERE = agent-lee-live/hosted_binding.py.
# WHEN = 2026-12-16.
# HOW = Env-bound HTTPS endpoints, bounded probes, schema checks, no values logged, explicit blocker reasons.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Hosted binding verification. Never claims production operation without real endpoints."""

from __future__ import annotations

import json
import os
import urllib.request
from urllib.parse import urlparse
from typing import Dict, List, Optional

REQUIRED = (
    "LEEWAY_RUNTIME_MCP_URL",
    "LEEWAY_MODEL_HUB_URL",
    "LEEWAY_GPU_INFERENCE_URL",
    "LEEWAY_VOICE_URL",
    "LEEWAY_CONSCIOUSNESS_URL",
    "LEEWAY_CONTINUUM_URL",
)


class BindingError(RuntimeError):
    """Raised when a required hosted binding is missing or unverified."""


class RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise BindingError("REDIRECT_REJECTED")


def probe(name: str, schema_check) -> Dict[str, object]:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return {"name": name, "configured": False, "verified": False, "reason": "NOT_BOUND"}
    try:
        parsed = urlparse(raw)
    except ValueError:
        return {"name": name, "configured": True, "verified": False, "reason": "URL_INVALID"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost")):
        return {"name": name, "configured": True, "verified": False, "reason": "ENDPOINT_NOT_AUTHORIZED"}
    try:
        request = urllib.request.Request(raw + ("/health" if not raw.endswith("/health") else ""),
                                         headers={"Accept": "application/json"})
        with urllib.request.build_opener(RejectRedirect()).open(request, timeout=5) as response:
            if response.geturl() != request.full_url:
                return {"name": name, "configured": True, "verified": False, "reason": "REDIRECT_REJECTED"}
            raw_payload = response.read(65537)
            if len(raw_payload) > 65536:
                return {"name": name, "configured": True, "verified": False, "reason": "RESPONSE_TOO_LARGE"}
            payload = json.loads(raw_payload.decode())
    except BindingError:
        return {"name": name, "configured": True, "verified": False, "reason": "REDIRECT_REJECTED"}
    except Exception as exc:
        return {"name": name, "configured": True, "verified": False,
                "reason": "PROBE_FAILED", "detail": type(exc).__name__}
    if not isinstance(payload, dict) or not schema_check(payload):
        return {"name": name, "configured": True, "verified": False, "reason": "SCHEMA_MISMATCH"}
    return {"name": name, "configured": True, "verified": True, "reason": "VERIFIED"}


def verify() -> Dict[str, object]:
    checks = [
        probe("LEEWAY_RUNTIME_MCP_URL", lambda value: value.get("service") == "leeway-runtime-fabric"),
        probe("LEEWAY_MODEL_HUB_URL", lambda value: value.get("service") == "LEEWAY_MODEL_HUB"),
        probe("LEEWAY_GPU_INFERENCE_URL",
              lambda value: value.get("serviceId") == "leeway.gpu.service"
              and value.get("modelInference") is True and value.get("gpuVerified") is True),
        probe("LEEWAY_VOICE_URL", lambda value: value.get("voice_loaded") is True),
        probe("LEEWAY_CONSCIOUSNESS_URL",
              lambda value: value.get("identity") == "LEEWAY_MACHINE_CONSCIOUSNESS"),
        probe("LEEWAY_CONTINUUM_URL", lambda value: value.get("status") in ("READY", "PASS")),
    ]
    health_passed = all(item["verified"] is True for item in checks)
    return {
        "schema": "leeway.agent-lee.hosted-bindings.v1",
        "healthProbesPassed": health_passed,
        "operational": False,
        "productionReady": False,
        "operationAcceptance": "NOT_OBSERVED",
        "checks": checks,
        "blockers": [item["name"] + ":" + str(item["reason"]) for item in checks
                     if item["verified"] is not True] + ["GOVERNED_OPERATION_ACCEPTANCE_NOT_OBSERVED"],
        "claimBoundary": "Endpoint verification is not Veritas, receipt, physical audibility or sustained 24/7 evidence.",
        "primaryPcFallback": "PROHIBITED",
    }
