# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.LIVE_BRIDGE
# TAG: LEEWAY.AGENT_LEE_LIVE_BRIDGE.CANONICAL_PERSONA.V2
# 5WH:
# WHAT = Original Agent Lee live bridge with canonical Persona assets bound at initialization.
# WHY = Remove hardcoded Persona construction and Ollama dependency; fail closed on divergent identity assets.
# WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; modifies the original runtime only.
# WHERE = agent-lee-live/server.py (original owning runtime; unversioned local artifact).
# WHEN = 2026-12-16.
# HOW = Resolve canonical Persona System through persona_binding, verify pinned hashes, require owner grant, and route inference only to an authorized LeeWay provider.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Original Agent Lee live bridge - canonical Persona binding revision.

Owning repository identity is UNVERIFIED locally; this file is the original
unversioned runtime repaired in place. No second Agent Lee runtime is created.
"""
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import persona_binding
import context_orchestrator
import persona_execution

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "audio"
AUDIO.mkdir(parents=True, exist_ok=True)
OWNER_HEADER = "X-LeeWay-Owner-Token"

try:
    PERSONA = persona_binding.initialize()
except persona_binding.PersonaInitializationError as exc:
    print(f"AGENT_LEE_PERSONA_INIT_FAILED: {exc}", flush=True)
    sys.exit(2)
PERSONA_ROOT = Path(PERSONA["root"])

try:
    module_state = persona_execution.execute(PERSONA_ROOT, "engine.state")
    PERSONA_MODULES = {"status": "EXECUTED", "moduleSha256": module_state["moduleSha256"]}
except Exception as exc:
    PERSONA_MODULES = {"status": "BLOCKED", "error": str(exc)}


def readiness():
    """Conversation readiness reflects actual dependency health, not optimism."""
    current = context()
    blockers = []
    if PERSONA_MODULES["status"] != "EXECUTED":
        blockers.append("PERSONA_MODULE_EXECUTION_BLOCKED")
    if current["inference"]["status"] != "CONFIGURED":
        blockers.append("INFERENCE_PROVIDER_NOT_CONFIGURED")
    if str(current.get("formula", {}).get("status", "")) != "LEEWAY_FORMULA_V1_PASS":
        blockers.append("FORMULA_NOT_OBSERVED")
    if current.get("agentSkills", {}).get("ok") is not True:
        blockers.append("AGENT_SKILLS_NOT_OBSERVED")
    if current.get("voice", {}).get("ready") is not True:
        blockers.append("VOICE_NOT_OBSERVED")
    blockers.append("MACHINE_CONSCIOUSNESS_CARRIER_NOT_OBSERVED")
    return {
        "schema": "leeway.agent-lee.readiness.v1",
        "conversationReady": len(blockers) == 0,
        "canonicalPersona": True,
        "personaModuleExecution": PERSONA_MODULES,
        "dependencies": {
            "formula": current.get("formula"),
            "agentSkills": current.get("agentSkills"),
            "voice": current.get("voice"),
            "inference": current.get("inference"),
        },
        "blockers": blockers,
        "claimBoundary": "Read-only health projection; not Veritas, receipt or production acceptance.",
    }


def getj(url, timeout=8):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode())


def postj(url, payload, timeout=180, headers=None):
    merged = {"Content-Type": "application/json"}
    if headers:
        merged.update(headers)
    data = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, headers=merged, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


def context():
    out = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "persona": {
            "source": PERSONA["source"],
            "commit": PERSONA["commit"],
            "root": PERSONA["root"],
            "verifiedAssets": sorted(PERSONA["assets"].keys()),
        },
    }
    for name, url, fields in (
        ("formula", "http://127.0.0.1:4001/runtime/formula/v1/health",
         ["status", "formula", "goldenVectorPass", "specValid", "adapterRegistryPass", "kernelIntegrity", "specHash"]),
        ("agentSkills", "http://127.0.0.1:5327/health", ["ok", "app", "version"]),
        ("voice", "http://127.0.0.1:8092/voice-identity",
         ["voice_loaded", "voiceId", "speakerProfileId", "engine", "referenceAudioSHA256"]),
    ):
        try:
            payload = getj(url, timeout=2)
            out[name] = {key: payload.get(key) for key in fields}
        except Exception as exc:
            out[name] = {"status": "UNAVAILABLE", "error": str(exc)}
    endpoint = os.environ.get("LEEWAY_AGENT_LEE_INFERENCE_URL", "").strip()
    out["inference"] = {
        "status": "CONFIGURED" if endpoint else "NOT_CONFIGURED",
        "provider": "ORIGINAL_LEEWAY_PROVIDER_REQUIRED",
        "ollama": "PROHIBITED",
        "llamaCpp": "PROHIBITED",
    }
    out["digitalBrain"] = {
        "authority": "Creator > LeeWay Standards > Root of Trust > Runtime Fabric > Agent Lee",
        "personaSource": PERSONA["source"] + "@" + PERSONA["commit"],
        "threadModel": "8 hands / one mouth",
        "claimBoundary": "Health projection only; no persistent Brain state asserted here.",
    }
    return out


def answer(question, live_context):
    request = persona_binding.build_inference_request(
        PERSONA_ROOT,
        question,
        task_context="Original Agent Lee live bridge; governed response required.",
    )
    request["LIVE_CONTEXT"] = live_context
    token = os.environ.get("LEEWAY_AGENT_LEE_INFERENCE_TOKEN", "").strip()
    headers = {"Authorization": "Bearer " + token} if token else {}
    response = postj(request["endpoint"], request, headers=headers)
    text = response.get("text") or response.get("answer") or response.get("response") or ""
    return str(text).strip(), {
        "provider": request["endpoint"],
        "personaSource": request["personaSource"],
        "done": response.get("done"),
        "evalCount": response.get("eval_count"),
        "authorization": "OWNER_GRANT_REQUIRED" if not token else "PROVIDER_TOKEN_PRESENT",
    }


def voice(text):
    response = postj(
        "http://127.0.0.1:8092/tts",
        {"text": text, "voice": "agent-lee", "language": "en", "speed": 1.0},
    )
    name = os.path.basename(response["audio_path"])
    with urllib.request.urlopen(
        "http://127.0.0.1:8092/audio/" + urllib.parse.quote(name), timeout=60
    ) as source:
        data = source.read()
    (AUDIO / name).write_bytes(data)
    return "/audio/" + name, response, len(data)


class H(BaseHTTPRequestHandler):
    def cors(self):
        origin = self.headers.get("Origin", "*")
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, " + OWNER_HEADER)
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")

    def sendb(self, code, data, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.cors()
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        expected = os.environ.get("LEEWAY_AGENT_LEE_OWNER_TOKEN", "").strip()
        if not expected:
            self.sendb(503, json.dumps({
                "error": "AUTHORIZATION_NOT_CONFIGURED",
                "detail": "Set LEEWAY_AGENT_LEE_OWNER_TOKEN before issuing work.",
            }).encode(), "application/json")
            return False
        supplied = self.headers.get(OWNER_HEADER, "")
        if not hmac.compare_digest(supplied, expected):
            self.sendb(403, json.dumps({"error": "OWNER_GRANT_REQUIRED"}).encode(), "application/json")
            return False
        return True

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/health":
            return self.sendb(200, json.dumps(context()).encode(), "application/json")
        if path == "/readiness":
            return self.sendb(200, json.dumps(readiness()).encode(), "application/json")
        if path == "/persona":
            payload = {
                "source": PERSONA["source"],
                "commit": PERSONA["commit"],
                "root": PERSONA["root"],
                "assets": PERSONA["assets"],
                "status": "CANONICAL_HASH_VERIFIED",
            }
            try:
                payload["identityAttributes"] = persona_execution.identity_attributes(PERSONA_ROOT)
            except Exception as exc:
                payload["identityAttributes"] = {"status": "BLOCKED", "error": str(exc)}
            return self.sendb(200, json.dumps(payload).encode(), "application/json")
        if path.startswith("/audio/"):
            candidate = AUDIO / os.path.basename(path)
            return self.sendb(200, candidate.read_bytes(), "audio/wav") if candidate.exists() \
                else self.sendb(404, b"not found", "text/plain")
        return self.sendb(404, b"not found", "text/plain")

    def do_POST(self):
        try:
            if self.path in ("/ask", "/speak") and not self.authorized():
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/context-plan":
                try:
                    plan = context_orchestrator.build_context_plan(
                        PERSONA_ROOT,
                        body.get("conversation", ""),
                        int(body.get("profileTokens", 256)),
                        str(body.get("mode", "FULL_ACTIVE")),
                        capability=context_orchestrator.provider_capabilities,
                        request_id=str(body.get("requestId", "")),
                        tenant=str(body.get("tenant", "")),
                        cancelled=body.get("cancelled") is True,
                        grant_id=str(body.get("grantId", "")),
                        resource_tokens=int(body.get("resourceTokens", 0)),
                    )
                    if body.get("checkpoint") is True:
                        plan["checkpoint"] = context_orchestrator.checkpoint_plan(
                            plan, ROOT / "context-checkpoints"
                        )
                    return self.sendb(200, json.dumps(plan).encode(), "application/json")
                except context_orchestrator.ContextAdmissionError as exc:
                    return self.sendb(422, json.dumps({"error": str(exc)}).encode(), "application/json")
            if self.path == "/persona/execute":
                try:
                    result = persona_execution.execute(
                        PERSONA_ROOT,
                        str(body.get("command", "")),
                        body.get("payload", {}),
                    )
                    return self.sendb(200, json.dumps(result).encode(), "application/json")
                except persona_execution.PersonaExecutionError as exc:
                    return self.sendb(422, json.dumps({"error": str(exc)}).encode(), "application/json")
            if self.path == "/ask":
                question = (body.get("question") or "").strip()
                if not question:
                    raise ValueError("empty question")
                started = time.time()
                pre = context()
                text, model = answer(question, pre)
                post = context()
                receipt = {
                    "status": "EXECUTED_ANSWER" if text else "NO_PROVIDER_OUTPUT",
                    "question": question,
                    "route": [
                        "Creator -> Master Tablet -> Runtime Fabric -> Agent Lee",
                        PERSONA["source"] + "@" + PERSONA["commit"],
                        "Authorized LeeWay inference provider",
                    ],
                    "formulaFunnel": {
                        "pre": pre.get("formula"),
                        "post": post.get("formula"),
                        "numericEvaluation": "NOT_EXECUTED_MAPPING_NOT_APPROVED",
                    },
                    "context": post,
                    "model": model,
                    "latency_ms": {"reasoning": round((time.time() - started) * 1000)},
                    "evidenceBoundary": "Runtime output only; not Veritas, Receipt or production acceptance.",
                }
                return self.sendb(200, json.dumps({"answer": text, "receipt": receipt}).encode(), "application/json")
            if self.path == "/speak":
                text = (body.get("text") or "").strip()
                if not text:
                    raise ValueError("empty speech text")
                started = time.time()
                current = context()
                audio_url, provider, size = voice(text)
                return self.sendb(200, json.dumps({
                    "audio_url": audio_url,
                    "voice": {"voice": provider.get("voice"), "audio_bytes": size, "profile": current.get("voice")},
                    "latency_ms": {"voice": round((time.time() - started) * 1000)},
                }).encode(), "application/json")
            return self.sendb(404, b"not found", "text/plain")
        except Exception as exc:
            message = str(exc)
            code = 413 if "PERSONA_CONTEXT_BUDGET_EXCEEDED" in message else 500
            return self.sendb(code, json.dumps({"error": message}).encode(), "application/json")

    def log_message(self, fmt, *args):
        print(time.strftime("%H:%M:%S"), fmt % args, flush=True)


print("AGENT_LEE_LIVE_BRIDGE_READY canonical_persona=" +
      PERSONA["source"] + "@" + PERSONA["commit"], flush=True)
ThreadingHTTPServer(("127.0.0.1", 8770), H).serve_forever()
