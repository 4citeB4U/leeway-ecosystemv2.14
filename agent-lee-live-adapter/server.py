# LEX
# HEADER — WHO / WHAT / WHEN / WHERE / HOW / WHY
# Who: Lex (Codex), supporting Agent Lee integration
# What: Add opt-in hosted public conversation to the original Agent Lee carrier
# When: 2026-12-17 09:00 CST check-in cycle
# Where: Agent Lee live adapter
# How: Reuse original inference with bounded public admission and protected transport
# Why: Share the carrier while keeping owner operations behind their existing grant
# Engineering Loop Maintained: INVESTIGATE → DIAGNOSE → PLAN → IMPLEMENT → TEST → VALIDATE → REPAIR → RETEST → VERIFY → EVIDENCE → CHECKPOINT → CONTINUE
# LeeWay Standards Upheld: Original ownership, bounded execution, zero overwrite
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
import uuid
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import persona_binding
import context_orchestrator
import persona_execution
import model_matrix
import hosted_binding
import public_chat
import public_voice

PUBLIC_CHAT_LIMIT = public_chat.configured_limit()

ROOT = Path(__file__).resolve().parent


def matrix_provider(**request):
    endpoint = os.environ.get("LEEWAY_MODEL_MATRIX_PROVIDER_URL", "").strip()
    token = os.environ.get("LEEWAY_MODEL_MATRIX_PROVIDER_TOKEN", "").strip()
    if not endpoint or not token:
        raise model_matrix.MatrixError("MATRIX_PROVIDER_NOT_BOUND")
    from urllib.parse import urlparse
    parsed = urlparse(endpoint)
    if parsed.scheme not in ("https", "http") or (parsed.scheme == "http" and parsed.hostname not in ("127.0.0.1", "localhost")):
        raise model_matrix.MatrixError("MATRIX_PROVIDER_ENDPOINT_REJECTED")
    payload = json.dumps(request).encode()  # cancellation is propagated, never stripped
    req = urllib.request.Request(
        endpoint, data=payload, method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    )
    try:
        response = urllib.request.build_opener(hosted_binding.RejectRedirect()).open(req, timeout=30)
    except hosted_binding.BindingError as exc:
        raise model_matrix.MatrixError("MATRIX_PROVIDER_REDIRECT_REJECTED") from exc
    with response:
        if response.geturl() != endpoint:
            raise model_matrix.MatrixError("MATRIX_PROVIDER_REDIRECT_REJECTED")
        raw = response.read(262144 + 1)
        if len(raw) > 262144:
            raise model_matrix.MatrixError("MATRIX_PROVIDER_RESPONSE_TOO_LARGE")
        return json.loads(raw.decode())


def mc_evaluator(payload):
    endpoint = os.environ.get("LEEWAY_MC_EVALUATOR_URL", "").strip()
    token = os.environ.get("LEEWAY_MC_EVALUATOR_TOKEN", "").strip()
    if not endpoint or not token:
        raise model_matrix.MatrixError("MACHINE_CONSCIOUSNESS_NOT_BOUND")
    req = urllib.request.Request(
        endpoint, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    )
    try:
        with urllib.request.build_opener(hosted_binding.RejectRedirect()).open(req, timeout=30) as response:
            if response.geturl() != req.full_url:
                raise hosted_binding.BindingError("REDIRECT_REJECTED")
            return json.loads(response.read().decode())
    except hosted_binding.BindingError as exc:
        raise model_matrix.MatrixError("MACHINE_CONSCIOUSNESS_REDIRECT_REJECTED") from exc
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
    hosted = hosted_binding.verify()
    if hosted["healthProbesPassed"] is not True:
        blockers.append("HOSTED_BINDING_HEALTH_UNVERIFIED")
    if hosted["operational"] is not True:
        blockers.append("HOSTED_BINDINGS_NOT_OPERATIONAL")
    return {
        "schema": "leeway.agent-lee.readiness.v1",
        "conversationReady": len(blockers) == 0,
        "hostedBindings": hosted,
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
    with urllib.request.build_opener(hosted_binding.RejectRedirect()).open(request, timeout=timeout) as response:
        if response.geturl() != request.full_url:
            raise hosted_binding.BindingError("REDIRECT_REJECTED")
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


def answer(question, live_context, *, conversation=None):
    request = persona_binding.build_inference_request(
        PERSONA_ROOT,
        question,
        task_context="Original Agent Lee live bridge; governed response required.",
        conversation=conversation,
    )
    request["LIVE_CONTEXT"] = live_context
    token = os.environ.get("LEEWAY_AGENT_LEE_INFERENCE_TOKEN", "").strip()
    if not token:
        raise persona_binding.PersonaInitializationError("INFERENCE_PROVIDER_AUTHENTICATION_REQUIRED")
    headers = {"Authorization": "Bearer " + token}
    endpoint = request["endpoint"]
    parsed = urllib.parse.urlsplit(endpoint)
    local = parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1")
    if (parsed.scheme != "https" and not local) or not parsed.hostname or parsed.username or parsed.password:
        raise persona_binding.PersonaInitializationError("INFERENCE_ENDPOINT_REJECTED")
    req = urllib.request.Request(endpoint, data=json.dumps(request).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.build_opener(hosted_binding.RejectRedirect()).open(req, timeout=45) as upstream:
        if upstream.geturl() != endpoint:
            raise persona_binding.PersonaInitializationError("INFERENCE_REDIRECT_REJECTED")
        raw = upstream.read(262145)
        if len(raw) > 262144:
            raise persona_binding.PersonaInitializationError("INFERENCE_RESPONSE_TOO_LARGE")
        response = json.loads(raw.decode())
    if not isinstance(response, dict):
        raise persona_binding.PersonaInitializationError("INFERENCE_RESPONSE_INVALID")
    for key in ("sessionId", "turnId"):
        if key in request and response.get(key) != request[key]:
            raise persona_binding.PersonaInitializationError("INFERENCE_RESPONSE_CORRELATION_UNVERIFIED")
    text = response.get("text") or response.get("answer") or response.get("response") or ""
    if not isinstance(text, str):
        raise persona_binding.PersonaInitializationError("INFERENCE_RESPONSE_TEXT_INVALID")
    return str(text).strip(), {
        "provider": "CONFIGURED_ORIGINAL_PROVIDER",
        "correlation": {key: response[key] for key in ("sessionId", "turnId") if key in request},
        "historyState": "CLIENT_CONTEXT_NOT_CANONICAL_CONTINUUM",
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
        allowed = [item.strip() for item in
                   os.environ.get("LEEWAY_ALLOWED_ORIGINS", "").split(",") if item.strip()]
        origin = self.headers.get("Origin", "")
        self.send_header("Access-Control-Allow-Origin", origin if origin in allowed else "null")
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-LeeWay-CSRF")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Credentials", "true" if origin in allowed else "false")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")

    def sendb(self, code, data, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.cors()
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        """Original ingress: service owner grant or validated Zitadel session.
        Tenant and grant are taken from trusted ingress, never from request JSON."""
        self.session_tenant = os.environ.get("LEEWAY_SESSION_TENANT", "").strip()
        self.session_grant = os.environ.get("LEEWAY_SESSION_GRANT", "").strip()
        introspection = os.environ.get("LEEWAY_ZITADEL_USERINFO_URL", "").strip()
        cookie = self.headers.get("Cookie", "")
        if introspection and cookie:
            try:
                request = urllib.request.Request(introspection, headers={"Cookie": cookie})
                with urllib.request.urlopen(request, timeout=5) as response:
                    identity = json.loads(response.read().decode())
            except Exception as exc:
                self.sendb(403, json.dumps({"error": "SESSION_INTROSPECTION_FAILED",
                                            "detail": str(exc)}).encode(), "application/json")
                return False
            scopes = identity.get("scope", "")
            scopes = scopes.split() if isinstance(scopes, str) else (scopes or [])
            if identity.get("active") is not True or "agent.lee.use" not in scopes:
                self.sendb(403, json.dumps({"error": "SESSION_SCOPE_REQUIRED"}).encode(), "application/json")
                return False
            self.session_tenant = str(identity.get("tenant") or self.session_tenant)
            self.session_grant = str(identity.get("grant") or self.session_grant)
            return True
        expected = os.environ.get("LEEWAY_AGENT_LEE_OWNER_TOKEN", "").strip()
        if not expected:
            self.sendb(503, json.dumps({
                "error": "AUTHORIZATION_NOT_CONFIGURED",
                "detail": "Owner grant or authenticated session ingress required.",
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
            return self.sendb(200, json.dumps({
                "status": "SERVING",
                "canonicalPersona": True,
                "personaModuleExecution": PERSONA_MODULES["status"],
                "claimBoundary": "Minimal health only; detailed state requires authorization.",
            }).encode(), "application/json")
        if not self.authorized():
            return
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

    def public_answer(self):
        origin = self.headers.get("Origin", "")
        if not public_chat.allowed_origin(origin):
            return self.sendb(404, b'{"error":"PUBLIC_CHAT_UNAVAILABLE"}', "application/json")
        if self.headers.get("Transfer-Encoding") or self.headers.get_content_type() != "application/json":
            return self.sendb(415, b'{"error":"JSON_REQUIRED"}', "application/json")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                return self.sendb(413, b'{"error":"BODY_SIZE_INVALID"}', "application/json")
            body = json.loads(self.rfile.read(length))
            turn = persona_binding.conversation_input(body)
        except (ValueError, TypeError, persona_binding.PersonaInitializationError):
            return self.sendb(400, b'{"error":"CONVERSATION_INVALID"}', "application/json")
        if not PUBLIC_CHAT_LIMIT.acquire():
            return self.sendb(429, b'{"error":"PUBLIC_CHAT_BUSY"}', "application/json")
        try:
            # Never project owner context, credentials, receipts or device capabilities to guests.
            text, model = answer(turn["question"], {"surface": "public", "tools": "unavailable"}, conversation=body)
            if not text:
                raise ValueError("NO_PROVIDER_OUTPUT")
            result = {"answer": text, **model["correlation"], "historyState": "CLIENT_CONTEXT_NOT_CANONICAL_CONTINUUM"}
            return self.sendb(200, json.dumps(result).encode(), "application/json")
        except Exception:
            return self.sendb(503, b'{"error":"AGENT_LEE_UNAVAILABLE"}', "application/json")
        finally:
            PUBLIC_CHAT_LIMIT.release()

    def public_speak(self):
        if not public_chat.allowed_origin(self.headers.get("Origin", "")):
            return self.sendb(404, b'{"error":"PUBLIC_VOICE_UNAVAILABLE"}', "application/json")
        if os.environ.get("LEEWAY_AGENT_LEE_PUBLIC_VOICE_ENABLED", "").lower() != "true":
            return self.sendb(503, b'{"error":"PUBLIC_VOICE_UNAVAILABLE"}', "application/json")
        if self.headers.get("Transfer-Encoding") or self.headers.get_content_type() != "application/json":
            return self.sendb(415, b'{"error":"JSON_REQUIRED"}', "application/json")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16000:
                return self.sendb(413, b'{"error":"BODY_SIZE_INVALID"}', "application/json")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or set(body) != {"text"} or not isinstance(body["text"], str) or not body["text"].strip() or len(body["text"]) > 1500:
                raise ValueError()
        except (ValueError, TypeError):
            return self.sendb(400, b'{"error":"VOICE_REQUEST_INVALID"}', "application/json")
        if not PUBLIC_CHAT_LIMIT.acquire():
            return self.sendb(429, b'{"error":"PUBLIC_CHAT_BUSY"}', "application/json")
        try:
            return self.sendb(200, public_voice.synthesize(body["text"]), "audio/wav")
        except Exception:
            return self.sendb(503, b'{"error":"PUBLIC_VOICE_UNAVAILABLE"}', "application/json")
        finally:
            PUBLIC_CHAT_LIMIT.release()

    def do_POST(self):
        if self.path == "/public/speak":
            return self.public_speak()
        if self.path == "/public/ask":
            return self.public_answer()
        try:
            if not self.authorized():
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > 65536:
                return self.sendb(413, json.dumps({"error": "REQUEST_BODY_TOO_LARGE"}).encode(), "application/json")
            body = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/matrix":
                try:
                    manifest = model_matrix.load_manifest(
                        os.environ.get("LEEWAY_MODEL_HUB_MANIFEST", "")
                    )
                    reconciled = model_matrix.reconcile_manifest(
                        manifest, str(body.get("modality", "text"))
                    )
                    targets = model_matrix.select_models(
                        reconciled, str(body.get("mode", "")),
                        [str(item) for item in body.get("modelIds", [])],
                    )
                    grants = json.loads(os.environ.get("LEEWAY_MATRIX_GRANTS", "{}"))
                    budget = {
                        "maxConcurrent": int(os.environ.get("LEEWAY_MATRIX_MAX_CONCURRENT", str(len(targets)))),
                        "grants": grants,
                        "aggregateGrant": os.environ.get("LEEWAY_MATRIX_AGGREGATE_GRANT", ""),
                    }
                    execution = model_matrix.dispatch(
                        targets,
                        str(body.get("mode", "")),
                        str(body.get("task", "")),
                        self.session_tenant,
                        str(uuid.uuid4()),
                        matrix_provider,
                        budget,
                        body.get("cancel") is True,
                    )
                    unified = model_matrix.aggregate(
                        execution,
                        persona_binding.build_system_prompt(PERSONA_ROOT, "model matrix unified response"),
                        mc_evaluator,
                    )
                    return self.sendb(200, json.dumps({"execution": execution, "unified": unified}).encode(), "application/json")
                except model_matrix.MatrixError as exc:
                    return self.sendb(422, json.dumps({"error": str(exc)}).encode(), "application/json")
            if self.path == "/context-plan":
                try:
                    plan = context_orchestrator.build_context_plan(
                        PERSONA_ROOT,
                        body.get("conversation", ""),
                        int(body.get("profileTokens", 256)),
                        str(body.get("mode", "FULL_ACTIVE")),
                        capability=context_orchestrator.provider_capabilities,
                        request_id=str(body.get("requestId", "")),
                        tenant=self.session_tenant,
                        cancelled=body.get("cancelled") is True,
                        grant_id=self.session_grant,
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
                try:
                    turn = persona_binding.conversation_input(body)
                except persona_binding.PersonaInitializationError as exc:
                    return self.sendb(400, json.dumps({"error": str(exc)}).encode(), "application/json")
                question = turn["question"]
                started = time.time()
                pre = context()
                text, model = answer(question, pre, conversation=body)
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
                return self.sendb(200, json.dumps({"answer": text, "receipt": receipt, **model["correlation"], "historyState": model["historyState"]}).encode(), "application/json")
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
host = os.environ.get("LEEWAY_AGENT_LEE_HOST", "127.0.0.1")
port = int(os.environ.get("PORT", "8770"))
ThreadingHTTPServer((host, port), H).serve_forever()
