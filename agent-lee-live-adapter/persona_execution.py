# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.PERSONA_EXECUTION
# TAG: LEEWAY.AGENT_LEE.CANONICAL_PERSONA_EXECUTION.V1
# 5WH:
# WHAT = Python-side executor for the original canonical Persona Engine, Poetry Bank and Lingo Worker modules.
# WHY = Demonstrate executable Persona behavior with pinned module identity, not file presence.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; host binding only.
# WHERE = agent-lee-live/persona_execution.py.
# WHEN = 2026-12-16.
# HOW = Hash-pin modules, invoke the original CommonJS interfaces through a bounded Node bridge, return structured evidence.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Executable Persona module binding and separate identity attributes."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

import persona_binding

BRIDGE = Path(__file__).resolve().parent / "persona_modules_bridge.cjs"
MODULE_PATHS = {
    "engine": "02_ENGINE/agentlee_persona_engine_v1_1.js",
    "poetry": "03_POETRY/agentlee_poetry_bank.js",
    "lingo": "04_LINGO/agentlee_lingo_worker.js",
}


# Independently recovered pins from the PR #7 technical review at Standards
# e6f6b66c5c0a132fb607f643abe420c2af341174. These are identity checks, not
# authority approval. Self-derived hashes are never accepted as expected values.
PINNED_MODULE_HASHES = {
    "engine": "ae12211be58df2ba67d68f9c98dbb9ac6f0f7b259b8d080bd0ab972e48f948e6",
    "poetry": "3dae0e233297419f84bb0c43465b2413f8e45daaaa644738e4de658341ed7ef0",
    "lingo": "9c93c415dd3100b554271a4b192001ec0a9db254cb6a64cad5d587e0ae66f985",
}
PINNED_HERITAGE_JSON = "3972b99b74f2c3abf751fb6dfc2518bc42619256ae01276c69bf0d9acb6f2607"


class PersonaExecutionError(RuntimeError):
    """Raised when original Persona modules cannot be executed safely."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(root: Path, command: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    persona_binding.initialize(str(root))  # canonical identity must verify first
    observed = {key: sha256_file(root / relative) for key, relative in MODULE_PATHS.items()}
    for key, expected_hash in PINNED_MODULE_HASHES.items():
        if observed[key] != expected_hash:
            raise PersonaExecutionError(
                f"PERSONA_MODULE_PIN_MISMATCH: {key} sha256={observed[key]} expected={expected_hash}"
            )
    if sha256_file(root / "06_HERITAGE" / "agentlee_heritage_canon.json") != PINNED_HERITAGE_JSON:
        raise PersonaExecutionError("HERITAGE_JSON_PIN_MISMATCH")
    environment = os.environ.copy()
    environment.update(
        {
            "LEEWAY_EXPECTED_ENGINE_SHA": PINNED_MODULE_HASHES["engine"],
            "LEEWAY_EXPECTED_POETRY_SHA": PINNED_MODULE_HASHES["poetry"],
            "LEEWAY_EXPECTED_LINGO_SHA": PINNED_MODULE_HASHES["lingo"],
        }
    )
    completed = subprocess.run(
        ["node", str(BRIDGE), str(root), command, json.dumps(payload or {})],
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
    )
    try:
        value = json.loads(completed.stdout.strip() or "{}")
    except ValueError as exc:
        raise PersonaExecutionError("PERSONA_BRIDGE_OUTPUT_INVALID: " + str(exc)) from exc
    if completed.returncode != 0 or value.get("ok") is not True:
        raise PersonaExecutionError(
            "PERSONA_MODULE_EXECUTION_FAILED: " + str(value.get("error", completed.stderr.strip()))
        )
    return value


def identity_attributes(root: Path, entity_authority: Optional[Path] = None) -> Dict[str, Any]:
    """Entity authority and constitutional Persona are separate identity attributes."""
    canonical = persona_binding.initialize(str(root))
    manifest = persona_binding.load_manifest(root)
    authority_path = entity_authority
    if authority_path is None:
        configured = os.environ.get("LEEWAY_ENTITY_AUTHORITY", "").strip()
        authority_path = Path(configured) if configured else Path(__file__).resolve().parent / \
            ".." / "runtime-fabric-phase4" / "agent-lee-entity-identity-runtime" / "entity-authority.json"
    if not authority_path.is_file():
        raise PersonaExecutionError(
            "ENTITY_AUTHORITY_NOT_AVAILABLE: set LEEWAY_ENTITY_AUTHORITY to the original Runtime Fabric artifact"
        )
    entity = json.loads(authority_path.read_text(encoding="utf-8-sig"))
    expected = {
        "authorityId": "agent-lee-entity-identity-authority",
        "agentId": "agent-lee",
    }
    for key, value in expected.items():
        if entity.get(key) != value:
            raise PersonaExecutionError("ENTITY_AUTHORITY_INVALID: " + key)
    return {
        "schema": "leeway.agent-lee.identity-attributes.v1",
        "separation": "Entity authority and constitutional Persona are distinct attributes; neither replaces the other.",
        "entityAuthority": {
            "authorityId": entity["authorityId"],
            "agentId": entity["agentId"],
            "entityName": entity["entityName"],
            "entityType": entity.get("entityType"),
            "owner": entity.get("owner"),
            "humanBoundary": entity.get("humanBoundary", {}),
            "receiptsRequired": entity.get("receiptsRequired"),
            "sha256": sha256_file(authority_path),
            "source": "4citeB4U/Leeway-Runtime-Fabric entity-identity-runtime",
        },
        "constitutionalPersona": {
            "source": canonical["source"],
            "commit": canonical["commit"],
            "superiorSha256": canonical["assets"]["superior"]["sha256"],
            "heritageSha256": canonical["assets"]["heritage_md"]["sha256"],
            "manifestSha256": canonical["assets"]["manifest"]["sha256"],
            "defaults": manifest.get("defaults", {}),
        },
        "claimBoundary": "Designed, governed identity; not biological human ancestry or lived experience.",
    }
