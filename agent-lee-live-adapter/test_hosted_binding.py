# LEX
# HEADER — WHO / WHAT / WHEN / WHERE / HOW / WHY
# Who: Lex (Codex), supporting Agent Lee integration
# What: Reject matrix provider redirects before forwarding credentials
# When: 2026-12-17 01:30 CST, 01:00 cycle
# Where: Agent Lee live adapter
# How: Reuse the existing redirect rejection handler and exercise a loopback regression
# Why: Prevent a redirected request from reaching an unapproved destination
# Engineering Loop Maintained: INVESTIGATE → DIAGNOSE → PLAN → IMPLEMENT → TEST → VALIDATE → REPAIR → RETEST → VERIFY → EVIDENCE → CHECKPOINT → CONTINUE
# LeeWay Standards Upheld: Original ownership, bounded execution, zero overwrite
# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.HOSTED_BINDING.TESTS
# TAG: LEEWAY.AGENT_LEE.HOSTED_BINDING.TESTS.V1
# WHAT = Deterministic tests for fail-closed hosted service binding verification.
# WHY = Prove readiness distinguishes local health from real hosted bindings without primary-PC fallback.
# WHO = OpenCode outside contributor under LeeWay Standards.
# WHERE = agent-lee-live/test_hosted_binding.py.
# WHEN = 2026-12-16.
# HOW = Synthetic loopback HTTP fixture with exact schemas; negative cases for missing and mismatched bindings.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Synthetic binding tests. No hosted service is claimed as live."""

import ast
import json
import urllib.request
import model_matrix
import os
import threading
import unittest
import unittest.mock
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import hosted_binding

PAYLOADS = {
    "/runtime/health": {"service": "leeway-runtime-fabric"},
    "/hub/health": {"service": "LEEWAY_MODEL_HUB"},
    "/gpu/health": {"serviceId": "leeway.gpu.service", "modelInference": True, "gpuVerified": True},
    "/voice/health": {"voice_loaded": True},
    "/mc/health": {"identity": "LEEWAY_MACHINE_CONSCIOUSNESS"},
    "/continuum/health": {"status": "READY"},
}
VARS = {
    "LEEWAY_RUNTIME_MCP_URL": "/runtime",
    "LEEWAY_MODEL_HUB_URL": "/hub",
    "LEEWAY_GPU_INFERENCE_URL": "/gpu",
    "LEEWAY_VOICE_URL": "/voice",
    "LEEWAY_CONSCIOUSNESS_URL": "/mc",
    "LEEWAY_CONTINUUM_URL": "/continuum",
}


class Handler(BaseHTTPRequestHandler):
    redirected_hits = 0

    def do_GET(self):
        if self.path == "/matrix-target":
            Handler.redirected_hits += 1
        if self.path == "/redirect/health":
            self.send_response(302)
            self.send_header("Location", "/redirect-target/health")
            self.end_headers()
            return
        if self.path == "/redirect-target/health":
            Handler.redirected_hits += 1
        payload = PAYLOADS.get(self.path, {"error": "UNKNOWN"})
        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path == "/matrix-redirect":
            self.send_response(302)
            self.send_header("Location", "/matrix-target")
            self.end_headers()
            return
        Handler.redirected_hits += 1
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args):
        pass


class HostedBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def bind(self):
        for name, path in VARS.items():
            os.environ[name] = f"http://127.0.0.1:{self.port}{path}"

    def clear(self):
        for name in VARS:
            os.environ.pop(name, None)

    def tearDown(self):
        self.clear()

    def test_01_all_bindings_verified(self):
        self.bind()
        result = hosted_binding.verify()
        self.assertTrue(result["healthProbesPassed"])
        self.assertFalse(result["operational"])
        self.assertFalse(result["productionReady"])
        self.assertEqual(result["blockers"], ["GOVERNED_OPERATION_ACCEPTANCE_NOT_OBSERVED"])

    def test_02_missing_binding_fails_closed(self):
        self.bind()
        os.environ.pop("LEEWAY_VOICE_URL", None)
        result = hosted_binding.verify()
        self.assertFalse(result["operational"])
        self.assertIn("LEEWAY_VOICE_URL:NOT_BOUND", result["blockers"])

    def test_03_schema_mismatch_fails_closed(self):
        self.bind()
        PAYLOADS["/voice/health"] = {"voice_loaded": False}
        try:
            result = hosted_binding.verify()
            self.assertFalse(result["operational"])
            self.assertIn("LEEWAY_VOICE_URL:SCHEMA_MISMATCH", result["blockers"])
        finally:
            PAYLOADS["/voice/health"] = {"voice_loaded": True}

    def test_04_no_values_or_secrets_leaked(self):
        self.bind()
        result = json.dumps(hosted_binding.verify())
        self.assertNotIn(f"127.0.0.1:{self.port}", result)

    def test_05_no_primary_pc_fallback(self):
        self.clear()
        result = hosted_binding.verify()
        self.assertFalse(result["operational"])
        self.assertEqual(result["primaryPcFallback"], "PROHIBITED")

    def test_06_non_object_health_is_denied(self):
        self.bind()
        old = PAYLOADS["/voice/health"]
        try:
            for value in (None, [], "ready", True):
                PAYLOADS["/voice/health"] = value
                result = hosted_binding.verify()
                self.assertFalse(result["healthProbesPassed"])
                self.assertIn("LEEWAY_VOICE_URL:SCHEMA_MISMATCH", result["blockers"])
        finally:
            PAYLOADS["/voice/health"] = old

    def test_07_redirect_not_followed(self):
        self.bind()
        Handler.redirected_hits = 0
        os.environ["LEEWAY_VOICE_URL"] = f"http://127.0.0.1:{self.port}/redirect"
        result = hosted_binding.verify()
        self.assertIn("LEEWAY_VOICE_URL:REDIRECT_REJECTED", result["blockers"])
        self.assertEqual(Handler.redirected_hits, 0)

    def test_08_matrix_provider_rejects_redirect_before_following(self):
        # Load only the original transport function to avoid starting the Persona runtime.
        source = (Path(__file__).parent / "server.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "matrix_provider")
        scope = {"os": os, "json": json, "urllib": urllib, "model_matrix": model_matrix,
                 "hosted_binding": hosted_binding}
        exec(compile(ast.Module(body=[function], type_ignores=[]), "server.py", "exec"), scope)
        Handler.redirected_hits = 0
        with unittest.mock.patch.dict(os.environ, {
            "LEEWAY_MODEL_MATRIX_PROVIDER_URL": f"http://127.0.0.1:{self.port}/matrix-redirect",
            "LEEWAY_MODEL_MATRIX_PROVIDER_TOKEN": "synthetic-test-token",
        }):
            with self.assertRaises(model_matrix.MatrixError):
                scope["matrix_provider"](modelId="fixture")
        self.assertEqual(Handler.redirected_hits, 0)


    def test_09_adjacent_transports_reject_redirects(self):
        source = (Path(__file__).parent / "server.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                     and node.name in ("mc_evaluator", "postj")]
        scope = {"os": os, "json": json, "urllib": urllib, "model_matrix": model_matrix,
                 "hosted_binding": hosted_binding}
        exec(compile(ast.Module(body=functions, type_ignores=[]), "server.py", "exec"), scope)
        endpoint = f"http://127.0.0.1:{self.port}"
        with unittest.mock.patch.dict(os.environ, {
            "LEEWAY_MC_EVALUATOR_URL": endpoint + "/matrix-redirect",
            "LEEWAY_MC_EVALUATOR_TOKEN": "synthetic-test-token",
        }):
            Handler.redirected_hits = 0
            with self.assertRaises(model_matrix.MatrixError):
                scope["mc_evaluator"]({})
            self.assertEqual(Handler.redirected_hits, 0)
            with self.assertRaises(hosted_binding.BindingError):
                scope["postj"](endpoint + "/matrix-redirect", {}, headers={"Authorization": "Bearer synthetic-test-token"})
            self.assertEqual(Handler.redirected_hits, 0)
            os.environ["LEEWAY_MC_EVALUATOR_URL"] = endpoint + "/direct"
            self.assertEqual(scope["mc_evaluator"]({}), {})
            self.assertEqual(scope["postj"](endpoint + "/direct", {}), {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
