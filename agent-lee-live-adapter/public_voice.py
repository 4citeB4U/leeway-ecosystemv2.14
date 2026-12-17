# LEX
# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.PUBLIC_VOICE
# TAG: LEEWAY.AGENT_LEE.PUBLIC_VOICE.V1
# WHAT = Bind approved Voice Fabric synthesis to the original public carrier.
# WHY = Keep the selected Agent Lee voice under host authority.
# WHO = LeeWay Industries; Lex (Codex) source contributor.
# WHERE = agent-lee-live-adapter/public_voice.py
# WHEN = 2026-12-17
# HOW = Use the configured Voice Fabric synthesis endpoint with bounded responses.
# LICENSE: Existing LeeWay source terms remain unchanged.
"""Host-selected Voice Fabric synthesis for the optional public surface."""
import base64
import binascii
import json
import os
import urllib.parse
import urllib.request

from hosted_binding import RejectRedirect


class PublicVoiceError(RuntimeError):
    pass


def synthesize(text):
    if os.environ.get("LEEWAY_AGENT_LEE_PUBLIC_VOICE_ENABLED", "").lower() != "true":
        raise PublicVoiceError("VOICE_NOT_ENABLED")
    endpoint = os.environ.get("LEEWAY_AGENT_LEE_VOICE_SYNTHESIS_URL", "").strip()
    voice_id = os.environ.get("LEEWAY_AGENT_LEE_VOICE_PACKAGE_ID", "").strip()
    token = os.environ.get("LEEWAY_AGENT_LEE_VOICE_TOKEN", "").strip()
    try:
        url = urllib.parse.urlsplit(endpoint)
        local = url.scheme == "http" and url.hostname in ("127.0.0.1", "localhost", "::1")
        if ((url.scheme != "https" and not local) or not url.hostname or url.username
                or url.password or url.query or url.fragment or url.path != "/api/local/synthesize"
                or (not local and not token)):
            raise PublicVoiceError("VOICE_BINDING_INVALID")
    except ValueError as exc:
        raise PublicVoiceError("VOICE_BINDING_INVALID") from exc
    if not voice_id or not isinstance(text, str) or not text.strip() or len(text) > 1500:
        raise PublicVoiceError("VOICE_REQUEST_INVALID")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(endpoint, method="POST", headers=headers,
        data=json.dumps({"text": text.strip(), "voicePackageId": voice_id}).encode())
    try:
        with urllib.request.build_opener(RejectRedirect()).open(request, timeout=180) as response:
            if response.geturl() != endpoint:
                raise PublicVoiceError("VOICE_REDIRECT_REJECTED")
            raw = response.read(11000001)
        if len(raw) > 11000000:
            raise PublicVoiceError("VOICE_RESPONSE_TOO_LARGE")
        payload = json.loads(raw.decode())
        if payload.get("format") != "wav" or not isinstance(payload.get("audioContent"), str):
            raise PublicVoiceError("VOICE_RESPONSE_INVALID")
        audio = base64.b64decode(payload["audioContent"], validate=True)
        if len(audio) < 44 or audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
            raise PublicVoiceError("VOICE_WAV_INVALID")
        return audio
    except (ValueError, TypeError, AttributeError, binascii.Error) as exc:
        raise PublicVoiceError("VOICE_RESPONSE_INVALID") from exc
