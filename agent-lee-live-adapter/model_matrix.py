# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.INTELLIGENCE.MODEL_MATRIX
# TAG: LEEWAY.AGENT_LEE.MODEL_MATRIX_ADAPTER.V2
# 5WH:
# WHAT = Concurrent SINGLE_MODEL / MODEL_TEAM / FULL_MATRIX orchestration with strict admission and evidence gates.
# WHY = PR #7 review 7787466413: FULL_MATRIX must never pass when models execute sequentially or lack provider-issued sessions.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; orchestration only.
# WHERE = agent-lee-live/model_matrix.py.
# WHEN = 2026-12-16.
# HOW = Trusted manifest reconciliation, preflight capacity/grants, provider-issued sessions and attested intervals, independent result verification, authoritative MC aggregation.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Model-matrix orchestration for Agent Lee. Not a competing Model Hub."""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

SINGLE_MODEL = "SINGLE_MODEL"
MODEL_TEAM = "MODEL_TEAM"
FULL_MATRIX = "FULL_MATRIX"
MODES = (SINGLE_MODEL, MODEL_TEAM, FULL_MATRIX)
FORBIDDEN_BACKENDS = ("ollama", "llamacpp", "llama.cpp")
SHA_RE = __import__("re").compile(r"^[a-f0-9]{64}$")


class MatrixError(RuntimeError):
    """Raised when a required matrix gate is not satisfied."""


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    modality: str
    admitted: bool
    qualification: str
    tokenizer_sha256: str
    catalog_sha256: str
    implementation_sha256: str
    issuer_verified: bool
    expiry_valid: bool

    @property
    def language_capable(self) -> bool:
        return self.modality in ("text", "multimodal")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def reconcile_manifest(manifest: Dict[str, Any], task_modality: str = "text") -> Dict[str, Any]:
    """Explicit reconciliation with reasons. Malformed/duplicate identities are rejected, not dropped."""
    if not isinstance(manifest, dict):
        raise MatrixError("MANIFEST_INVALID")
    entries = manifest.get("models")
    if not isinstance(entries, list) or not entries:
        raise MatrixError("MANIFEST_MODELS_INVALID")
    specs: List[ModelSpec] = []
    intended: List[str] = []
    exclusions: List[Dict[str, str]] = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise MatrixError("MANIFEST_ENTRY_INVALID")
        model_id = str(entry.get("id") or entry.get("modelId") or "").strip()
        if not model_id:
            raise MatrixError("MODEL_ID_INVALID")
        if model_id in seen:
            raise MatrixError("DUPLICATE_MODEL_IDENTITY: " + model_id)
        seen.add(model_id)
        intended.append(model_id)
        backend = str(entry.get("backend") or "").lower()
        reason = ""
        if any(token in backend for token in FORBIDDEN_BACKENDS):
            reason = "FORBIDDEN_BACKEND"
        elif entry.get("admitted") is not True:
            reason = "NOT_ADMITTED"
        elif entry.get("issuerVerified") is not True:
            reason = "ISSUER_NOT_VERIFIED"
        elif entry.get("expiryValid") is not True:
            reason = "GRANT_EXPIRED"
        elif not SHA_RE.match(str(entry.get("tokenizerSha256") or "")):
            reason = "TOKENIZER_HASH_INVALID"
        elif not SHA_RE.match(str(entry.get("catalogSha256") or "")):
            reason = "CATALOG_HASH_INVALID"
        else:
            modality = str(entry.get("modality") or "").lower()
            if not modality:
                reason = "MODALITY_UNDECLARED"
            elif task_modality == "text" and modality == "video":
                reason = "MODALITY_INCOMPATIBLE"
        if reason:
            exclusions.append({"modelId": model_id, "reason": reason})
            continue
        specs.append(ModelSpec(
            model_id=model_id, modality=str(entry.get("modality")).lower(),
            admitted=True, qualification=str(entry.get("qualification") or "NOT_QUALIFIED"),
            tokenizer_sha256=str(entry["tokenizerSha256"]), catalog_sha256=str(entry["catalogSha256"]),
            implementation_sha256=str(entry.get("implementationSha256") or "0" * 64),
            issuer_verified=True, expiry_valid=True,
        ))
    return {
        "source": str(manifest.get("source") or "ORIGINAL_MODEL_HUB_MANIFEST"),
        "revision": str(manifest.get("revision") or ""),
        "intended": sorted(intended),
        "admitted": sorted(specs, key=lambda item: item.model_id),
        "exclusions": exclusions,
        "taskModality": task_modality,
        "inventoryIsNotGrant": True,
    }


def load_manifest(path_value: str) -> Dict[str, Any]:
    path = Path(path_value)
    if not path.is_file():
        raise MatrixError("MODEL_HUB_MANIFEST_NOT_BOUND")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError) as exc:
        raise MatrixError("MODEL_HUB_MANIFEST_INVALID: " + str(exc)) from exc


def select_models(reconciled: Dict[str, Any], mode: str, requested: List[str]) -> List[ModelSpec]:
    if mode not in MODES:
        raise MatrixError("MODE_INVALID")
    specs = reconciled["admitted"]
    by_id = {spec.model_id: spec for spec in specs}
    if mode == SINGLE_MODEL:
        if len(requested) != 1 or requested[0] not in by_id:
            raise MatrixError("SINGLE_MODEL_REQUIRES_ONE_ADMITTED_MODEL")
        return [by_id[requested[0]]]
    if mode == MODEL_TEAM:
        if not requested or len(set(requested)) != len(requested):
            raise MatrixError("TEAM_MEMBERSHIP_INVALID")
        missing = [item for item in requested if item not in by_id]
        if missing:
            raise MatrixError("TEAM_MODEL_NOT_ADMITTED: " + ", ".join(missing))
        return [by_id[item] for item in requested]
    if reconciled["exclusions"]:
        raise MatrixError(
            "FULL_MATRIX_MEMBERSHIP_INCOMPLETE: " +
            ", ".join(item["modelId"] + ":" + item["reason"] for item in reconciled["exclusions"])
        )
    if sorted(by_id) != list(reconciled["intended"]):
        raise MatrixError("FULL_MATRIX_MEMBERSHIP_MISMATCH")
    return list(specs)


def preflight(mode: str, specs: List[ModelSpec], budget: Dict[str, Any]) -> None:
    """No dispatch before capacity and grants are admitted."""
    grants = budget.get("grants") or {}
    aggregate_grant = str(budget.get("aggregateGrant") or "")
    if not aggregate_grant:
        raise MatrixError("AGGREGATE_GRANT_NOT_ADMITTED")
    for spec in specs:
        if not grants.get(spec.model_id):
            raise MatrixError("MODEL_GRANT_NOT_ADMITTED: " + spec.model_id)
    maximum = budget.get("maxConcurrent")
    if not isinstance(maximum, int) or maximum < 1:
        raise MatrixError("CONCURRENCY_CAPACITY_INVALID")
    if mode in (FULL_MATRIX, MODEL_TEAM) and len(specs) > 1 and maximum < len(specs):
        raise MatrixError("CONCURRENCY_CAPACITY_INSUFFICIENT: need " + str(len(specs)) + ", have " + str(maximum))


def validate_provider_result(spec: ModelSpec, request: Dict[str, Any], value: Dict[str, Any]) -> None:
    if not isinstance(value, dict):
        raise MatrixError("PROVIDER_RESULT_INVALID")
    for field in ("modelId", "requestId", "tenant", "turnId"):
        if value.get(field) != request.get(field):
            raise MatrixError("PROVIDER_RESULT_BINDING_MISMATCH: " + field)
    if not str(value.get("sessionId") or "").strip():
        raise MatrixError("PROVIDER_SESSION_NOT_ISSUED")
    if not str(value.get("text") or "").strip():
        raise MatrixError("PROVIDER_RESULT_EMPTY")
    if not isinstance(value.get("executionStart"), (int, float)) or not isinstance(value.get("executionEnd"), (int, float)):
        raise MatrixError("PROVIDER_INTERVAL_NOT_ATTESTED")
    if value["executionEnd"] <= value["executionStart"]:
        raise MatrixError("PROVIDER_INTERVAL_INVALID")
    evidence = value.get("evidence")
    if not isinstance(evidence, dict) or not SHA_RE.match(str(evidence.get("resultSha256") or "")):
        raise MatrixError("PROVIDER_EVIDENCE_INVALID")
    verification = value.get("verification")
    if not isinstance(verification, dict) or verification.get("independentVerified") is not True \
            or not SHA_RE.match(str(verification.get("receiptSha256") or "")):
        raise MatrixError("PROVIDER_RESULT_NOT_INDEPENDENTLY_VERIFIED")
    if not SHA_RE.match(str(value.get("tokenizerSha256") or "")) or \
            value.get("tokenizerSha256") != spec.tokenizer_sha256:
        raise MatrixError("PROVIDER_TOKENIZER_MISMATCH")


def dispatch(
    specs: List[ModelSpec], mode: str, task: str, tenant: str, turn_id: str,
    provider: Callable[..., Dict[str, Any]], budget: Dict[str, Any], cancel: bool,
) -> Dict[str, Any]:
    preflight(mode, specs, budget)
    wall_start = time.time()
    results: List[Dict[str, Any]] = []

    def run(spec: ModelSpec) -> Dict[str, Any]:
        request = {
            "modelId": spec.model_id,
            "requestId": str(uuid.uuid4()),
            "tenant": tenant,
            "turnId": turn_id,
            "task": task,
            "tokenizerSha256": spec.tokenizer_sha256,
            "implementationSha256": spec.implementation_sha256,
            "grant": budget["grants"][spec.model_id],
            "aggregateGrant": budget["aggregateGrant"],
            "cancel": cancel,
        }
        try:
            value = provider(**request)
            validate_provider_result(spec, request, value)
            status = "OK"
        except Exception as exc:
            value = {}
            status = "FAILED: " + str(exc)
        return {
            "modelId": spec.model_id,
            "requestId": request["requestId"],
            "sessionId": value.get("sessionId", ""),
            "status": status,
            "result": value,
            "attestedStart": value.get("executionStart"),
            "attestedEnd": value.get("executionEnd"),
        }

    with ThreadPoolExecutor(max_workers=budget["maxConcurrent"]) as pool:
        futures = [pool.submit(run, spec) for spec in specs]
        for future in as_completed(futures):
            results.append(future.result())
    results.sort(key=lambda item: item["modelId"])
    starts = [item["attestedStart"] for item in results if item["attestedStart"] is not None]
    ends = [item["attestedEnd"] for item in results if item["attestedEnd"] is not None]
    overlap = False
    if len(specs) > 1 and len(starts) == len(specs) and len(ends) == len(specs):
        overlap = max(starts) < min(ends)
    all_ok = all(item["status"] == "OK" for item in results)
    distinct_sessions = len({item["sessionId"] for item in results}) == len(specs)
    if mode == FULL_MATRIX:
        if not all_ok:
            status = "FULL_MATRIX_INCOMPLETE"
        elif not overlap:
            status = "FULL_MATRIX_SEQUENTIAL_REJECTED"
        elif not distinct_sessions:
            status = "FULL_MATRIX_SESSION_COLLISION"
        else:
            status = "FULL_MATRIX_OK"
    elif mode == MODEL_TEAM and len(specs) > 1:
        status = "TEAM_OK" if all_ok and overlap and distinct_sessions else "TEAM_CONCURRENCY_REJECTED"
    else:
        status = "OK" if all_ok and distinct_sessions else "FAILED"
    return {
        "schema": "leeway.agent-lee.model-matrix.execution.v2",
        "mode": mode,
        "turnId": turn_id,
        "tenant": tenant,
        "intendedMembers": sorted(spec.model_id for spec in specs),
        "preflight": {"maxConcurrent": budget["maxConcurrent"],
                      "aggregateGrant": budget["aggregateGrant"],
                      "grants": sorted(budget["grants"])},
        "models": results,
        "overlap": {
            "observed": overlap,
            "source": "PROVIDER_ATTESTED_INTERVALS",
            "wallSecondsDiagnostic": round(time.time() - wall_start, 6),
        },
        "status": status,
        "claimBoundary": "Provider attestation is not physical GPU inference or independent Veritas.",
    }


def aggregate(execution: Dict[str, Any], persona_system: str,
              mc_evaluator: Callable[[Dict[str, Any]], Dict[str, Any]]) -> Dict[str, Any]:
    allowed = ("OK", "TEAM_OK", "FULL_MATRIX_OK")
    if execution["status"] not in allowed:
        raise MatrixError("AGGREGATION_BLOCKED: " + execution["status"])
    if execution["mode"] == FULL_MATRIX and execution["status"] != "FULL_MATRIX_OK":
        raise MatrixError("AGGREGATION_BLOCKED_FULL_MATRIX")
    payload = {"turnId": execution["turnId"], "tenant": execution["tenant"],
               "intendedMembers": list(execution["intendedMembers"]),
               "models": execution["models"], "overlap": execution["overlap"]}
    decision = mc_evaluator(payload)
    if not isinstance(decision, dict) or decision.get("evaluationAuthoritative") is not True:
        raise MatrixError("MC_DECISION_NOT_AUTHORITATIVE")
    if decision.get("turnId") != execution["turnId"] or decision.get("tenant") != execution["tenant"]:
        raise MatrixError("MC_DECISION_BINDING_MISMATCH")
    if sorted(decision.get("modelSet") or []) != list(execution["intendedMembers"]):
        raise MatrixError("MC_DECISION_MEMBERSHIP_MISMATCH")
    if not str(decision.get("unifiedText") or "").strip():
        raise MatrixError("MC_DECISION_EMPTY")
    return {
        "schema": "leeway.agent-lee.unified-response.v2",
        "persona": "4citeB4U/LeeWay-Standards@e6f6b66c5c0a132fb607f643abe420c2af341174",
        "personaSystem": persona_system,
        "machineConsciousness": decision,
        "provenance": [
            {"modelId": item["modelId"], "requestId": item["requestId"],
             "sessionId": item["sessionId"], "evidence": item["result"].get("evidence")}
            for item in execution["models"]
        ],
        "unifiedText": str(decision["unifiedText"]),
        "claimBoundary": "Ensemble orchestration, not native MoE weights or a summed context window.",
    }
