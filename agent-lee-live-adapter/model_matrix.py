# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.INTELLIGENCE.MODEL_MATRIX
# TAG: LEEWAY.AGENT_LEE.MODEL_MATRIX_ADAPTER.V1
# 5WH:
# WHAT = Concurrent SINGLE_MODEL / MODEL_TEAM / FULL_MATRIX orchestration adapter for admitted Model Hub identities.
# WHY = Agent Lee must use individual models, selected teams or the full admitted matrix concurrently without becoming a competing Model Hub.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; orchestration only.
# WHERE = agent-lee-live/model_matrix.py.
# WHEN = 2026-12-16.
# HOW = Trusted manifest and provider injection, isolated sessions/requests, bounded concurrent dispatch, overlap evidence, Machine Consciousness aggregation.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Model-matrix orchestration for Agent Lee.

Original authorities remain authoritative: Model Hub owns admitted identities and
lifecycle, Machineconsciousness controls policy and aggregation, Formula/Runtime
admit resources, the logical LeeWay GPU executes. This module only dispatches
bounded concurrent work and records evidence.
"""

from __future__ import annotations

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


class MatrixError(RuntimeError):
    """Raised when the requested matrix cannot be admitted or executed."""


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    modality: str
    admitted: bool
    qualification: str
    tokenizer_sha256: str
    catalog_sha256: str

    @property
    def language_capable(self) -> bool:
        return self.modality in ("text", "multimodal")


def reconcile_manifest(manifest: Dict[str, Any], task_modality: str = "text") -> List[ModelSpec]:
    """Reconcile the original Model Hub manifest. No local catalog is duplicated."""
    if not isinstance(manifest, dict):
        raise MatrixError("MANIFEST_INVALID")
    entries = manifest.get("models")
    if not isinstance(entries, list) or not entries:
        raise MatrixError("MANIFEST_MODELS_INVALID")
    specs: List[ModelSpec] = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        model_id = str(entry.get("id") or entry.get("modelId") or "").strip()
        if not model_id or model_id in seen:
            continue
        backend = str(entry.get("backend") or "").lower()
        if any(token in backend for token in FORBIDDEN_BACKENDS):
            continue
        if entry.get("admitted") is not True:
            continue
        modality = str(entry.get("modality") or "text").lower()
        if task_modality != "video" and modality == "video":
            continue  # video generation specialist is not an ordinary language LLM
        spec = ModelSpec(
            model_id=model_id,
            modality=modality,
            admitted=True,
            qualification=str(entry.get("qualification") or "NOT_QUALIFIED"),
            tokenizer_sha256=str(entry.get("tokenizerSha256") or ""),
            catalog_sha256=str(entry.get("catalogSha256") or ""),
        )
        if task_modality == "text" and not spec.language_capable:
            continue
        specs.append(spec)
        seen.add(model_id)
    if not specs:
        raise MatrixError("NO_ADMITTED_MODELS_FOR_TASK")
    return sorted(specs, key=lambda item: item.model_id)


def load_manifest(path_value: str) -> Dict[str, Any]:
    path = Path(path_value)
    if not path.is_file():
        raise MatrixError("MODEL_HUB_MANIFEST_NOT_BOUND: set LEEWAY_MODEL_HUB_MANIFEST")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError) as exc:
        raise MatrixError("MODEL_HUB_MANIFEST_INVALID: " + str(exc)) from exc


def select_models(specs: List[ModelSpec], mode: str, requested: List[str]) -> List[ModelSpec]:
    if mode not in MODES:
        raise MatrixError("MODE_INVALID: " + str(mode))
    by_id = {spec.model_id: spec for spec in specs}
    if mode == SINGLE_MODEL:
        if len(requested) != 1 or requested[0] not in by_id:
            raise MatrixError("SINGLE_MODEL_REQUIRES_ONE_ADMITTED_MODEL")
        return [by_id[requested[0]]]
    if mode == MODEL_TEAM:
        if not requested:
            raise MatrixError("TEAM_REQUIRES_MODELS")
        missing = [item for item in requested if item not in by_id]
        if missing:
            raise MatrixError("TEAM_MODEL_NOT_ADMITTED: " + ", ".join(missing))
        return [by_id[item] for item in requested]
    return list(specs)  # FULL_MATRIX: every reconciled admitted model, never a subset


def dispatch(
    specs: List[ModelSpec],
    mode: str,
    task: str,
    tenant: str,
    turn_id: str,
    provider: Callable[..., Dict[str, Any]],
    budget: Dict[str, Any],
    cancel,
    slow_provider_fallback: bool = False,
) -> Dict[str, Any]:
    """Run bounded concurrent work. Provider receives isolated IDs per model."""
    started = time.time()
    results: List[Dict[str, Any]] = []
    max_workers = max(1, min(len(specs), int(budget.get("maxConcurrent", len(specs)))))

    def run(spec: ModelSpec) -> Dict[str, Any]:
        request_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        model_start = time.time()
        try:
            value = provider(
                model_id=spec.model_id,
                request_id=request_id,
                session_id=session_id,
                task=task,
                tenant=tenant,
                turn_id=turn_id,
                tokenizer_sha256=spec.tokenizer_sha256,
                budget=budget,
                cancel=cancel,
            )
            status = "OK"
        except Exception as exc:
            value = {}
            status = "FAILED: " + str(exc)
        model_end = time.time()
        return {
            "modelId": spec.model_id,
            "modality": spec.modality,
            "requestId": request_id,
            "sessionId": session_id,
            "status": status,
            "result": value,
            "executionStart": model_start,
            "executionEnd": model_end,
            "evidence": value.get("evidence", "NOT_PROVIDED"),
        }

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(run, spec) for spec in specs]
        for future in as_completed(futures):
            results.append(future.result())
    results.sort(key=lambda item: item["modelId"])
    starts = [item["executionStart"] for item in results]
    ends = [item["executionEnd"] for item in results]
    all_ok = all(item["status"] == "OK" for item in results)
    overlap = False
    if len(results) > 1:
        overlap = max(starts) < min(ends)
    if mode == FULL_MATRIX and not all_ok:
        overall = "FULL_MATRIX_INCOMPLETE"
    elif not all_ok:
        overall = "PARTIAL"
    else:
        overall = "OK"
    return {
        "schema": "leeway.agent-lee.model-matrix.execution.v1",
        "mode": mode,
        "turnId": turn_id,
        "tenant": tenant,
        "admissionSource": "ORIGINAL_MODEL_HUB_MANIFEST",
        "models": results,
        "overlap": {
            "observed": overlap,
            "firstStart": min(starts),
            "lastEnd": max(ends),
            "wallSeconds": round(time.time() - started, 6),
            "note": "Overlapping intervals are concurrency evidence, not model inference qualification.",
        },
        "status": overall,
        "authority": "Machine Consciousness controls aggregation; Model Hub owns identities; LeeWay GPU executes.",
        "ollama": "PROHIBITED",
        "llamaCpp": "PROHIBITED",
    }


def aggregate(
    execution: Dict[str, Any],
    persona_system: str,
    mc_evaluator: Callable[[List[Dict[str, Any]]], Dict[str, Any]],
) -> Dict[str, Any]:
    """One canonical response. Machine Consciousness evaluates disagreement; no majority vote as truth."""
    if execution["status"] != "OK":
        raise MatrixError("AGGREGATION_BLOCKED: " + execution["status"])
    decision = mc_evaluator(execution["models"])
    if not isinstance(decision, dict) or decision.get("evaluated") is not True:
        raise MatrixError("MACHINE_CONSCIOUSNESS_DECISION_INVALID")
    return {
        "schema": "leeway.agent-lee.unified-response.v1",
        "persona": "4citeB4U/LeeWay-Standards@e6f6b66c5c0a132fb607f643abe420c2af341174",
        "personaSystem": persona_system,
        "machineConsciousness": decision,
        "provenance": [
            {"modelId": item["modelId"], "requestId": item["requestId"],
             "sessionId": item["sessionId"], "evidence": item["evidence"]}
            for item in execution["models"]
        ],
        "unifiedText": str(decision.get("unifiedText") or ""),
        "claimBoundary": "Ensemble orchestration, not native MoE weights or a summed context window.",
    }
