# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.PERSONA_BINDING
# TAG: LEEWAY.AGENT_LEE.CANONICAL_PERSONA_BINDING.V1
# 5WH:
# WHAT = Host adapter that resolves and verifies the canonical Agent Lee Persona System for the existing live runtime.
# WHY = Replace hardcoded Persona construction and prevent silent fallback to divergent packaged assets.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; this is a host binding, not a new Persona engine.
# WHERE = agent-lee-live/persona_binding.py (host adapter for the original owning runtime).
# WHEN = 2026-12-16.
# HOW = Resolve assets portably, verify pinned SHA-256 identities from Standards commit e6f6b66c, fail closed on divergence, and build the inference request without Ollama/llama.cpp.
# CHAIN: Standards -> Root of Trust -> Runtime Fabric -> Agent Lee runtime -> this binding -> canonical Persona assets.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Canonical Persona binding for the original Agent Lee live runtime.

This module is a host adapter. It does not define a second Agent Lee identity,
a second Persona engine, or a new authority. It resolves the existing canonical
Agent_Lee_Persona_System assets, verifies their pinned SHA-256 identities, and
returns an assembled system prompt to the existing runtime.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

CANONICAL_SOURCE = "4citeB4U/LeeWay-Standards"
CANONICAL_COMMIT = "e6f6b66c5c0a132fb607f643abe420c2af341174"
CANONICAL_RELATIVE_ROOT = "Agent_Lee_Persona_System"

# Pinned identities measured from canonical commit e6f6b66c on 2026-12-16.
PINNED = {
    "superior": (
        "01_SUPERIOR_PROMPT/Agent_Lee_Superior_Prompt.md",
        "59cfeb04c2a0f4e8c239270880e56dde182075283735b98b919926c8b4f0ed17",
    ),
    "heritage_md": (
        "06_HERITAGE/agentlee_heritage_canon.md",
        "27bcfabee0ae9cb478cf0cef4ea48939be07f4e1396a54b7f756dced6baecb44",
    ),
    "heritage_json": (
        "06_HERITAGE/agentlee_heritage_canon.json",
        None,  # measured at initialization; no production claim without pin
    ),
    "manifest": (
        "05_MANIFEST/agentlee_persona_manifest.json",
        "d85204f7c1e50175324667d24c0c40770107e8e48069a2e063096f2c6ce47400",
    ),
    "engine": ("02_ENGINE/agentlee_persona_engine_v1_1.js", None),
    "poetry": ("03_POETRY/agentlee_poetry_bank.js", None),
    "lingo": ("04_LINGO/agentlee_lingo_worker.js", None),
}

KNOWN_DIVERGENT_SUPERIOR = {
    "12a961e301d73cdc6f345b4f27c5f9a489aae51f63ac837a416914014f05f870": (
        "v1.2.0 CANDIDATE_AMENDMENT (9,404 bytes), not approved in this session"
    ),
    "b8f9f11a1657e701c9b86ec76aebce8f816df2771ee54b47b2a7e2e1e9bd61cd": (
        "6,781-byte local variant, not approved in this session"
    ),
}


class PersonaInitializationError(RuntimeError):
    """Raised when canonical Persona identity cannot be established."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_persona_root(explicit: Optional[str] = None) -> Path:
    """Portable discovery: explicit env/argument, then a relative local binding.

    No drive letter or home directory is encoded as a universal requirement.
    """
    candidates: List[Path] = []
    value = explicit or os.environ.get("LEEWAY_PERSONA_ROOT", "")
    if value:
        candidates.append(Path(value).expanduser())
    here = Path(__file__).resolve().parent
    candidates.append(here / "persona" / CANONICAL_RELATIVE_ROOT)
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    raise PersonaInitializationError(
        "PERSONA_ROOT_UNRESOLVED: set LEEWAY_PERSONA_ROOT to a canonical "
        f"{CANONICAL_SOURCE}@{CANONICAL_COMMIT} checkout of {CANONICAL_RELATIVE_ROOT}. "
        "No drive-specific default is permitted."
    )


def _candidate_paths(root: Path, relative: str) -> List[Path]:
    """Source directory is authoritative; packaged assets are checked, not trusted."""
    return [root / relative, root / "assets" / relative]


def verify_assets(root: Path) -> Dict[str, Dict[str, Any]]:
    """Verify every required asset; fail closed on divergence or absence."""
    report: Dict[str, Dict[str, Any]] = {}
    problems: List[str] = []
    for key, (relative, pinned) in PINNED.items():
        paths = [p for p in _candidate_paths(root, relative) if p.is_file()]
        if not paths:
            problems.append(f"{key}: MISSING {relative}")
            continue
        actual = sha256_file(paths[0])
        packaged = paths[1] if len(paths) > 1 else None
        packaged_hash = sha256_file(packaged) if packaged else None
        pinned_ok = pinned is None or actual == pinned
        packaged_ok = packaged is None or pinned is None or packaged_hash == pinned
        if not pinned_ok:
            note = KNOWN_DIVERGENT_SUPERIOR.get(actual, "unapproved variant")
            problems.append(
                f"{key}: HASH_MISMATCH source={paths[0]} sha256={actual} ({note})"
            )
        if not packaged_ok:
            note = KNOWN_DIVERGENT_SUPERIOR.get(packaged_hash, "unapproved variant")
            problems.append(
                f"{key}: PACKAGED_ASSET_DIVERGENCE path={packaged} "
                f"sha256={packaged_hash} ({note})"
            )
        report[key] = {
            "path": str(paths[0]),
            "sha256": actual,
            "pinned": pinned,
            "pinned_ok": pinned_ok,
            "packaged_path": str(packaged) if packaged else None,
            "packaged_sha256": packaged_hash,
            "packaged_ok": packaged_ok,
        }
    if problems:
        raise PersonaInitializationError(
            "CANONICAL_PERSONA_IDENTITY_FAILED source="
            f"{CANONICAL_SOURCE}@{CANONICAL_COMMIT} :: " + " | ".join(problems)
        )
    return report


def load_text(root: Path, key: str) -> str:
    relative, _ = PINNED[key]
    return (root / relative).read_text(encoding="utf-8")


def load_manifest(root: Path) -> Dict[str, Any]:
    try:
        value = json.loads(load_text(root, "manifest"))
        return value if isinstance(value, dict) else {}
    except (ValueError, OSError):
        return {}


def select_voice_mode(manifest: Dict[str, Any], requested: Optional[str] = None) -> str:
    allowed = {"neutral", "grounded", "operator", "professor", "story", "high-flow"}
    raw = str(requested or manifest.get("defaultVoiceMode") or "operator").strip().lower()
    return raw if raw in allowed else "operator"


def build_system_prompt(root: Path, task_context: str = "No task context supplied.") -> str:
    """Assemble from canonical assets. The Persona engine remains the authority;
    this only supplies verified asset text to the existing inference request."""
    superior = load_text(root, "superior").strip()
    heritage = load_text(root, "heritage_md").strip()
    manifest = load_manifest(root)
    voice_mode = select_voice_mode(manifest)
    defaults = manifest.get("defaults", {})
    return "\n\n".join(
        [
            "AGENT LEE PERSONA CONTRACT:",
            "One governed Agent Lee identity under Creator/Human Authority > "
            "LeeWay Standards > Root of Trust > Runtime Fabric. Schema-first, "
            "personality-second. Expression does not grant authority.",
            f"PERSONA SOURCE: {CANONICAL_SOURCE}@{CANONICAL_COMMIT}",
            "SUPERIOR PROMPT (canonical, hash verified):",
            superior,
            "HERITAGE CANON (canonical, hash verified):",
            heritage,
            f"SELECTED VOICE MODE: {voice_mode}",
            f"PERSONA DEFAULTS: {json.dumps(defaults, sort_keys=True)}",
            "ENGINEERING LOOP: INVESTIGATE → DIAGNOSE → PLAN → IMPLEMENT → TEST → "
            "VALIDATE → REPAIR → RETEST → VERIFY → EVIDENCE → CHECKPOINT → CONTINUE",
            f"CURRENT TASK CONTEXT: {task_context}",
        ]
    )


# Limits measured from the original LeeWay Model Hub qualified GPU client:
# src/qualified-gpu-client.mjs rejects prompt.length > 4096 and maxNewTokens
# outside 1..64. These are interface facts, not invented provider policy.
MAX_PROMPT_JS_UNITS = 4096
MAX_NEW_TOKENS = 64


def js_string_units(text: str) -> int:
    """JavaScript String.length equivalent (UTF-16 code units)."""
    return sum(2 if ord(character) > 0xFFFF else 1 for character in text)


def measure_persona_budget(root: Path, question: str = "") -> Dict[str, Any]:
    system = build_system_prompt(root)
    units = js_string_units(system) + js_string_units(question)
    return {
        "systemJsUnits": js_string_units(system),
        "questionJsUnits": js_string_units(question),
        "totalJsUnits": units,
        "providerLimitJsUnits": MAX_PROMPT_JS_UNITS,
        "overBy": max(0, units - MAX_PROMPT_JS_UNITS),
        "fits": units <= MAX_PROMPT_JS_UNITS,
        "maxNewTokens": MAX_NEW_TOKENS,
    }


def build_inference_request(
    root: Path,
    question: str,
    task_context: str = "No task context supplied.",
) -> Dict[str, Any]:
    """Build the governed provider request. No Ollama or llama.cpp route exists."""
    endpoint = os.environ.get("LEEWAY_AGENT_LEE_INFERENCE_URL", "").strip()
    if not endpoint:
        raise PersonaInitializationError(
            "INFERENCE_PROVIDER_NOT_CONFIGURED: LEEWAY_AGENT_LEE_INFERENCE_URL "
            "must name an authorized original LeeWay inference provider. "
            "Ollama/llama.cpp fallback is prohibited."
        )
    budget = measure_persona_budget(root, question)
    if not budget["fits"]:
        raise PersonaInitializationError(
            "PERSONA_CONTEXT_BUDGET_EXCEEDED: canonical Superior Prompt and Heritage "
            f"consume {budget['totalJsUnits']} JS string units against qualified GPU "
            f"client limit {budget['providerLimitJsUnits']} (over by {budget['overBy']}). "
            "Silent truncation, identity omission and unauthorized providers are prohibited. "
            "Owner action: extend the qualified Model Hub/GPU context interface."
        )
    system = build_system_prompt(root, task_context)
    return {
        "endpoint": endpoint,
        "schema": "leeway.agent-lee.inference-request.v1",
        "personaSource": f"{CANONICAL_SOURCE}@{CANONICAL_COMMIT}",
        "system": system,
        "messages": [{"role": "user", "content": question}],
        "maxNewTokens": MAX_NEW_TOKENS,
        "authorization": "OWNER_GRANT_REQUIRED",
    }


def initialize(explicit_root: Optional[str] = None) -> Dict[str, Any]:
    root = resolve_persona_root(explicit_root)
    report = verify_assets(root)
    return {
        "ok": True,
        "root": str(root),
        "source": CANONICAL_SOURCE,
        "commit": CANONICAL_COMMIT,
        "assets": report,
        "systemPrompt": build_system_prompt(root, "runtime initialization"),
    }
