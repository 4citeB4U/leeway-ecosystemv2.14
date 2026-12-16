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

import json
import os
import threading
import unittest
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
    def do_GET(self):
        payload = PAYLOADS.get(self.path, {"error": "UNKNOWN"})
        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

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
        self.assertTrue(result["operational"])
        self.assertEqual(result["blockers"], [])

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
