# LEX
# HEADER — WHO / WHAT / WHEN / WHERE / HOW / WHY
# Who: Lex (Codex)
# What: Record hosted public conversation integration requirements
# When: 2026-12-17, 09:00 CST check-in cycle
# Where: agent-lee-live-adapter/PUBLIC_CHAT_DEPLOYMENT.md
# How: Preserve existing carrier and explicit deployment gates
# Why: Keep website and tablet on one governed Agent Lee service
# Engineering Loop Maintained: INVESTIGATE → DIAGNOSE → PLAN → IMPLEMENT → TEST → VALIDATE → REPAIR → RETEST → VERIFY → EVIDENCE → CHECKPOINT → CONTINUE
# LeeWay Standards Upheld: Evidence honesty, original authority, zero overwrite

# Public conversation deployment

The optional POST /public/ask route runs inside the original Agent Lee process and uses its canonical persona and configured inference provider. It returns only the answer and correlation fields. Owner routes retain their existing authorization. Browser history is ephemeral client context, not canonical Continuum memory.

Public chat is disabled by default. Enable only after the deployment owner has approved the public surface, configured HTTPS ingress and edge abuse controls, and qualified the original inference provider. Configure LEEWAY_AGENT_LEE_PUBLIC_CHAT_ENABLED=true and LEEWAY_ALLOWED_ORIGINS with exact website and tablet origins. Origin checks are browser controls and do not authenticate callers. The process-wide rate and concurrency bounds can be set with LEEWAY_AGENT_LEE_PUBLIC_CHAT_RPM and LEEWAY_AGENT_LEE_PUBLIC_CHAT_CONCURRENCY. Configure upstream authorization only on the server. Never put owner or provider tokens in frontend builds.

The host may set LEEWAY_AGENT_LEE_HOST and PORT. The default remains loopback port 8770. Use a trusted HTTPS reverse proxy with request timeouts and per-client abuse controls. Configure the canonical persona checkout through LEEWAY_PERSONA_ROOT, and the authorized original inference URL and token through LEEWAY_AGENT_LEE_INFERENCE_URL and LEEWAY_AGENT_LEE_INFERENCE_TOKEN.

The current qualified GPU client accepts at most 4096 JavaScript string units. The canonical persona measured 15064 units before the question on 2026-12-17. The original provider owner must qualify an interface that admits the complete prompt and conversation. Do not truncate identity or silently change providers. Until this gate passes, the public route returns 503 and is not production-ready.

Run python -m unittest -v test_public_chat.py with the pinned persona checkout available. The positive HTTP fixture overrides the budget only within a test subprocess and uses a local test provider. It does not establish production inference. The unmodified canonical-budget test must reject the currently unqualified provider path.

## Hosted package

The Dockerfile packages the original server and seven pinned canonical Persona assets. Build with `docker build -t leeway-agent-lee agent-lee-live-adapter`. The image listens on PORT and runs as a non-root user. The existing adapter CI builds the image and checks /health. That check establishes startup and Persona module execution only.

For an authorized host, set the build root to `agent-lee-live-adapter` and use the included Dockerfile. Configure HTTPS ingress, the original qualified inference provider and server-only credentials through the host's protected configuration. Keep public chat disabled until owner approval, edge controls, provider qualification and independent release acceptance. The current 4096-unit provider limit still blocks live inference. Never use /health as production conversation acceptance.

## Approved voice

Public playback is disabled by default. An authorized host may bind the original Voice Fabric Studio `/api/local/synthesize` interface through `LEEWAY_AGENT_LEE_VOICE_SYNTHESIS_URL`, select the approved `LEEWAY_AGENT_LEE_VOICE_PACKAGE_ID`, and supply `LEEWAY_AGENT_LEE_VOICE_TOKEN` for HTTPS ingress. Enable `LEEWAY_AGENT_LEE_PUBLIC_VOICE_ENABLED=true` only after approval and edge abuse controls. The same public origin allowlist and process bounds apply. The browser receives WAV audio from the original carrier. No browser TTS fallback is selected. The local HTTP exception is for loopback development only.

The HTTP regression uses a test-only synthesis fixture and verifies WAV transport. Actual approved voice identity, audibility and production qualification require separate evidence. Responses longer than 1500 characters cannot be synthesized through this route.
