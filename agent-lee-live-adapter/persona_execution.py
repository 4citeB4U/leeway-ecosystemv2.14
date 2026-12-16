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


class PersonaExecutionError(RuntimeError):
    """Raised when original Persona modules cannot be executed safely."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(root: Path, command: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    persona_binding.initialize(str(root))  # canonical identity must verify first
    environment = os.environ.copy()
    environment.update(
        {
            "LEEWAY_EXPECTED_ENGINE_SHA": sha256_file(root / MODULE_PATHS["engine"]),
            "LEEWAY_EXPECTED_POETRY_SHA": sha256_file(root / MODULE_PATHS["poetry"]),
            "LEEWAY_EXPECTED_LINGO_SHA": sha256_file(root / MODULE_PATHS["lingo"]),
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
