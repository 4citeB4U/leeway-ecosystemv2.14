# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.CONTEXT_ORCHESTRATION
# TAG: LEEWAY.AGENT_LEE.SCALABLE_CONTEXT_ADAPTER.V1
# 5WH:
# WHAT = Agent Lee-side context admission and paged-context envelope adapter for the original LeeWay GPU/Model Hub execution path.
# WHY = Preserve canonical identity without truncation and express long-context requirements without claiming unqualified capacity.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; host adapter, not a GPU engine or new authority.
# WHERE = agent-lee-live/context_orchestrator.py (Agent Lee runtime integration lane).
# WHEN = 2026-12-16.
# HOW = Hash-bound identity block, bounded paging, progressive admission profiles, explicit mode distinction, fail-closed on unadmitted capacity.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Context orchestration for Agent Lee's original runtime.

This module does not execute compute, does not allocate GPU/VRAM, and does not
claim million-token support. It builds an inspectable request envelope for the
original qualified GPU/Model Hub path and records what must be admitted by the
owning implementation before any long-context claim.
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.request
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import persona_binding

PROFILE_TOKENS = [256, 4096, 8192, 16384, 65536, 262144, 1_000_000, 10_000_000]
MODES = ("FULL_ACTIVE", "SPARSE", "RETRIEVAL", "PERSISTENT")
DEFAULT_ADMITTED_TOKENS = 256  # current prototype transformer profile
PAGE_UNITS = 4096  # bounded page size; not a model context claim


class ContextAdmissionError(RuntimeError):
    """Raised when an unadmitted or malformed context request is submitted."""


def digest(value: Any) -> str:
    data = value.encode("utf-8") if isinstance(value, str) else bytes(value)
    return hashlib.sha256(data).hexdigest()


def canonical_identity_block(root: Path) -> Dict[str, Any]:
    """Return the verified, hash-bound canonical identity block."""
    state = persona_binding.initialize(str(root))
    superior = persona_binding.load_text(root, "superior")
    heritage = persona_binding.load_text(root, "heritage_md")
    combined = superior + "\n\n" + heritage
    return {
        "source": state["source"],
        "commit": state["commit"],
        "superiorSha256": state["assets"]["superior"]["sha256"],
        "heritageSha256": state["assets"]["heritage_md"]["sha256"],
        "blockSha256": digest(combined),
        "jsUnits": persona_binding.js_string_units(combined),
        "truncation": "PROHIBITED",
    }


SEEN_REQUESTS: set[str] = set()
REPLAY_LOCK = threading.Lock()


def reserve_request(request_id: str) -> None:
    """Atomic replay reservation with an append-only development journal."""
    with REPLAY_LOCK:
        if request_id in SEEN_REQUESTS:
            raise ContextAdmissionError("REQUEST_REPLAYED")
        directory = os.environ.get("LEEWAY_REPLAY_JOURNAL_DIR", "").strip()
        if directory:
            target_dir = Path(directory)
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / (hashlib.sha256(request_id.encode("utf-8")).hexdigest() + ".reserved")
            try:
                with target.open("x", encoding="utf-8") as handle:
                    handle.write(request_id)
            except FileExistsError as exc:
                raise ContextAdmissionError("REQUEST_REPLAYED") from exc
        SEEN_REQUESTS.add(request_id)


def provider_capabilities() -> int:
    """Authenticated provider capability source. Never trusts caller-declared capacity."""
    endpoint = os.environ.get("LEEWAY_AGENT_LEE_PROVIDER_CAPABILITIES_URL", "").strip()
    token = os.environ.get("LEEWAY_AGENT_LEE_PROVIDER_TOKEN", "").strip()
    if not endpoint or not token:
        raise ContextAdmissionError(
            "PROVIDER_CAPABILITIES_NOT_BOUND: authenticated original provider capability source required"
        )
    try:
        request = urllib.request.Request(
            endpoint, headers={"Authorization": "Bearer " + token, "Accept": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            value = json.loads(response.read().decode())
    except Exception as exc:
        raise ContextAdmissionError("PROVIDER_CAPABILITIES_UNAVAILABLE: " + str(exc)) from exc
    if (
        value.get("schema") != "leeway.gpu.inference.v1"
        or value.get("serviceId") != "leeway.gpu.service"
        or value.get("modelInference") is not True
        or value.get("gpuVerified") is not True
    ):
        raise ContextAdmissionError("PROVIDER_CAPABILITIES_INVALID")
    declared = value.get("maxContextTokens")
    if not isinstance(declared, int) or declared < 1:
        raise ContextAdmissionError("PROVIDER_CONTEXT_CAPABILITY_NOT_DECLARED")
    return declared


def admitted_tokens(
    explicit: Optional[int] = None,
    capability: Optional[Callable[[], int]] = None,
) -> int:
    """Trusted capability wins. Explicit values are for deterministic tests only."""
    raw = capability() if capability is not None else explicit
    if raw is None:
        raw = DEFAULT_ADMITTED_TOKENS
    if not isinstance(raw, int) or raw < 1:
        raise ContextAdmissionError("ADMITTED_CONTEXT_TOKENS_INVALID")
    return raw


def page_conversation(conversation: str, page_units: int = PAGE_UNITS) -> List[Dict[str, Any]]:
    """Page bounded text with stable order and per-page hashes."""
    if not isinstance(conversation, str):
        raise ContextAdmissionError("CONVERSATION_INVALID")
    if page_units < 1 or page_units > 65536:
        raise ContextAdmissionError("PAGE_UNITS_INVALID")
    pages = []
    for index, start in enumerate(range(0, len(conversation), page_units)):
        segment = conversation[start : start + page_units]
        pages.append(
            {
                "index": index,
                "order": "IN_SEQUENCE",
                "jsUnits": persona_binding.js_string_units(segment),
                "sha256": digest(segment),
                "text": segment,
            }
        )
    return pages


def build_context_plan(
    root: Path,
    conversation: str,
    profile_tokens: int,
    mode: str,
    admitted: Optional[int] = None,
    capability: Optional[Callable[[], int]] = None,
    request_id: str = "",
    tenant: str = "",
    cancelled: bool = False,
    grant_id: str = "",
    resource_tokens: int = 0,
) -> Dict[str, Any]:
    """Build a bounded, auditable context envelope. No compute is executed here."""
    if mode not in MODES:
        raise ContextAdmissionError("CONTEXT_MODE_INVALID: " + str(mode))
    if cancelled:
        raise ContextAdmissionError("REQUEST_CANCELLED")
    if not tenant or len(tenant) > 128:
        raise ContextAdmissionError("TENANT_INVALID")
    if not request_id or len(request_id) > 128:
        raise ContextAdmissionError("REQUEST_ID_INVALID")
    if resource_tokens < 0:
        raise ContextAdmissionError("RESOURCE_TOKENS_INVALID")
    if resource_tokens > 0 and (not grant_id or len(grant_id) > 128):
        raise ContextAdmissionError("RESOURCE_GRANT_INVALID")
    target = admitted_tokens(admitted, capability)
    if resource_tokens > target:
        raise ContextAdmissionError("RESOURCE_ADMISSION_EXCEEDED")
    reserve_request(request_id)
    if profile_tokens not in PROFILE_TOKENS:
        raise ContextAdmissionError("PROFILE_NOT_DEFINED: " + str(profile_tokens))
    if profile_tokens > target:
        raise ContextAdmissionError(
            f"PROFILE_NOT_ADMITTED: requested {profile_tokens} tokens, "
            f"owner-admitted capacity {target}. Raise admission only through "
            "the original GPU/Model Hub owner's qualified implementation."
        )
    identity = canonical_identity_block(root)
    pages = page_conversation(conversation)
    total_units = identity["jsUnits"] + sum(page["jsUnits"] for page in pages)
    return {
        "schema": "leeway.agent-lee.context-plan.v1",
        "authority": "Creator > LeeWay Standards > Runtime Fabric > Agent Lee",
        "contextOwner": "4citeB4U/LeeWay-Edge-GPU + LeeWay-Model-Hub (not modified here)",
        "requestId": request_id,
        "tenant": tenant,
        "grantId": grant_id or "NONE",
        "resourceTokens": resource_tokens,
        "admissionSource": "PROVIDER_CAPABILITY" if capability is not None else "TEST_SYNTHETIC_OR_ENV",
        "identity": identity,
        "profile": {
            "requestedTokens": profile_tokens,
            "admittedTokens": target,
            "progressiveProfiles": list(PROFILE_TOKENS),
            "qualificationTargetTokens": 1_000_000,
            "scaleOutTargetTokens": 10_000_000,
            "status": "INTERMEDIATE_PLAN_NOT_QUALIFIED",
        },
        "mode": {
            "selected": mode,
            "distinction": "FULL_ACTIVE is exact active attention; SPARSE, RETRIEVAL "
            "and PERSISTENT are different capabilities and are never reported as full active context.",
        },
        "pages": pages,
        "measurement": {
            "identityJsUnits": identity["jsUnits"],
            "conversationJsUnits": sum(page["jsUnits"] for page in pages),
            "totalJsUnits": total_units,
            "tokenCount": "NOT_MEASURED_APPROVED_TOKENIZER_NOT_BOUND",
            "positionLimit": "NOT_MEASURED_MODEL_POSITIONAL_PROFILE_NOT_BOUND",
            "kvBytes": "NOT_MEASURED_PAGED_KV_NOT_BOUND",
            "compute": "NOT_EXECUTED_NO_PRIMARY_PC_GPU_RAM_USE",
        },
        "requirements": [
            "chunked token ingestion with stable order and causal masking",
            "paged K/V with LDWMD/VRAM/Storage Matrix backing",
            "blockwise attention and prefill under admitted lease/grant",
            "checkpoint and restart recovery with readback",
            "independent Veritas PRE/POST and Receipt Authority evidence",
        ],
        "truncation": "PROHIBITED",
        "provider": "ORIGINAL_LEEWAY_QUALIFIED_PATH_REQUIRED",
        "ollama": "PROHIBITED",
        "llamaCpp": "PROHIBITED",
    }


def read_pages(plan: Dict[str, Any], tenant: str) -> List[Dict[str, Any]]:
    """Tenant isolation: pages are readable only by their owning tenant."""
    if plan.get("tenant") != tenant:
        raise ContextAdmissionError("TENANT_ISOLATION_DENIED")
    for page in plan.get("pages", []):
        if digest(page["text"]) != page["sha256"]:
            raise ContextAdmissionError("PAGE_INTEGRITY_FAILED")
    return plan.get("pages", [])


def checkpoint_plan(plan: Dict[str, Any], directory: Path) -> Dict[str, Any]:
    """Write a development checkpoint and read it back. Not a Continuum claim."""
    directory.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(plan, sort_keys=True).encode("utf-8")
    path = directory / ("context-plan-" + hashlib.sha256(payload).hexdigest()[:16] + ".json")
    path.write_bytes(payload)
    reread = path.read_bytes()
    return {
        "status": "DEV_CHECKPOINT_READBACK",
        "path": str(path),
        "bytes": len(reread),
        "sha256": hashlib.sha256(reread).hexdigest(),
        "continuumState": "NOT_READ_BACK_CONTINUUM_NOT_BOUND",
    }
