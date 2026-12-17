# LEX
# HEADER — WHO / WHAT / WHEN / WHERE / HOW / WHY
# Who: Lex (Codex)
# What: Exercise the original carrier public route over HTTP
# When: 2026-12-17, 09:00 CST check-in cycle
# Where: agent-lee-live-adapter/test_public_chat.py
# How: Run the real server against a local test-only inference fixture
# Why: Check guest isolation and response correlation before deployment
# Engineering Loop Maintained: INVESTIGATE → DIAGNOSE → PLAN → IMPLEMENT → TEST → VALIDATE → REPAIR → RETEST → VERIFY → EVIDENCE → CHECKPOINT → CONTINUE
# LeeWay Standards Upheld: No production credentials, no external model claims
import json
import base64
import io
import wave
import os
import socket
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import public_chat

ROOT = Path(__file__).resolve().parent


class ProviderFixture(BaseHTTPRequestHandler):
    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/local/synthesize":
            if payload.get("voicePackageId") != "fixture-voice":
                self.send_error(400)
                return
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(b"\0\0" * 24)
            result = json.dumps({"format": "wav", "audioContent": base64.b64encode(buffer.getvalue()).decode()}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(result)
            return
        result = json.dumps({"answer": "Test fixture response", "sessionId": payload.get("sessionId"),
                             "turnId": payload.get("turnId")}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(result)

    def log_message(self, *args):
        pass


class PublicChatTests(unittest.TestCase):
    def test_origin_requires_explicit_opt_in(self):
        env = {"LEEWAY_ALLOWED_ORIGINS": "https://leewayindustrues.com"}
        self.assertFalse(public_chat.allowed_origin("https://leewayindustrues.com", env))
        env["LEEWAY_AGENT_LEE_PUBLIC_CHAT_ENABLED"] = "true"
        self.assertTrue(public_chat.allowed_origin("https://leewayindustrues.com", env))
        self.assertFalse(public_chat.allowed_origin("https://other.example", env))
        self.assertFalse(public_chat.allowed_origin("null", env))

    def test_limit_and_release(self):
        clock = [0]
        limit = public_chat.PublicChatLimit(2, 1, lambda: clock[0])
        self.assertTrue(limit.acquire())
        self.assertFalse(limit.acquire())
        limit.release()
        self.assertTrue(limit.acquire())
        limit.release()
        self.assertFalse(limit.acquire())
        clock[0] = 61
        self.assertTrue(limit.acquire())
        limit.release()

    def test_canonical_budget_blocks_unqualified_inference(self):
        self._exercise_server(False)

    def test_original_server_with_test_only_budget_override(self):
        self._exercise_server(True)

    def _exercise_server(self, override_budget):
        provider = ThreadingHTTPServer(("127.0.0.1", 0), ProviderFixture)
        thread = threading.Thread(target=provider.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(provider.server_close)
        self.addCleanup(provider.shutdown)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = dict(os.environ, PORT=str(port), LEEWAY_AGENT_LEE_HOST="127.0.0.1",
                   LEEWAY_ALLOWED_ORIGINS="https://leewayindustrues.com",
                   LEEWAY_AGENT_LEE_PUBLIC_CHAT_ENABLED="true",
                   LEEWAY_AGENT_LEE_PUBLIC_VOICE_ENABLED="true",
                   LEEWAY_AGENT_LEE_VOICE_PACKAGE_ID="fixture-voice",
                   LEEWAY_AGENT_LEE_VOICE_SYNTHESIS_URL=f"http://127.0.0.1:{provider.server_port}/api/local/synthesize",
                   LEEWAY_AGENT_LEE_VOICE_TOKEN="",
                   LEEWAY_AGENT_LEE_OWNER_TOKEN="test-owner-token",
                   LEEWAY_AGENT_LEE_INFERENCE_TOKEN="test-provider-token",
                   LEEWAY_AGENT_LEE_INFERENCE_URL=f"http://127.0.0.1:{provider.server_port}/infer")
        # Only the fixture process overrides the measured budget to exercise routing.
        # The production server and canonical provider limits remain unchanged.
        command = [sys.executable, str(ROOT / "server.py")]
        if override_budget:
            bootstrap = ("import persona_binding as p, runpy; "
                         "original = p.measure_persona_budget; "
                         "p.measure_persona_budget = lambda *a, **k: dict(original(*a, **k), fits=True); "
                         "runpy.run_path('server.py', run_name='__main__')")
            command = [sys.executable, "-c", bootstrap]
        proc = subprocess.Popen(command, cwd=ROOT,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        def stop():
            proc.terminate()
            proc.communicate(timeout=10)
        self.addCleanup(stop)
        base = f"http://127.0.0.1:{port}"
        for _ in range(150):
            try:
                urllib.request.urlopen(base + "/health", timeout=1).close()
                break
            except OSError:
                if proc.poll() is not None:
                    self.fail(proc.stdout.read().decode(errors="replace"))
                time.sleep(0.1)
        else:
            self.fail("Server did not start")
        def post(path, origin):
            body = json.dumps({"question": "Hello", "sessionId": "session-1", "turnId": "turn-1"}).encode()
            req = urllib.request.Request(base + path, data=body,
                headers={"Content-Type": "application/json", "Origin": origin})
            try:
                with urllib.request.urlopen(req, timeout=20) as response:
                    return response.status, json.loads(response.read())
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read())
        status, answer = post("/public/ask", "https://leewayindustrues.com")
        if override_budget:
            self.assertEqual(status, 200, answer)
            self.assertEqual(answer["answer"], "Test fixture response")
            self.assertEqual(answer["turnId"], "turn-1")
            self.assertNotIn("receipt", answer)
        else:
            self.assertEqual(status, 503, answer)
            self.assertEqual(answer["error"], "AGENT_LEE_UNAVAILABLE")
        self.assertEqual(post("/public/ask", "https://other.example")[0], 404)
        self.assertEqual(post("/ask", "https://leewayindustrues.com")[0], 403)
        voice_request = urllib.request.Request(base + "/public/speak",
            data=json.dumps({"text": "Hello"}).encode(),
            headers={"Content-Type": "application/json", "Origin": "https://leewayindustrues.com"})
        with urllib.request.urlopen(voice_request, timeout=20) as response:
            audio = response.read()
            self.assertEqual(response.headers.get_content_type(), "audio/wav")
            self.assertEqual((audio[:4], audio[8:12]), (b"RIFF", b"WAVE"))



if __name__ == "__main__":
    unittest.main()
