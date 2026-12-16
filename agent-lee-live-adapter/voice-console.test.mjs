/*
LEEWAY HEADER — DO NOT REMOVE
REGION: LEEWAY.AGENT_LEE.VOICE_CONSOLE.TESTS
TAG: LEEWAY.VOICE_CONSOLE.CONTRACT.TESTS.V1
WHAT = Hosted source contract checks for the authenticated Voice Fabric console.
WHY = Enforce PR #7 review fixes: no embedded owner token, no arbitrary runtime URL, admitted catalog, no silent fallback.
WHO = OpenCode outside contributor under LeeWay Standards.
WHERE = agent-lee-live-adapter/voice-console.test.mjs.
WHEN = 2026-12-16.
HOW = Read exact source bytes and assert required security contracts; no browser or audio claim.
LICENSE: Existing LeeWay source terms remain unchanged.
*/
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const source = fs.readFileSync(new URL('./voice-console.html', import.meta.url), 'utf8');

test('no protected owner token or arbitrary runtime URL in browser source', () => {
  assert.doesNotMatch(source, /OWNER_HEADER|X-LeeWay-Owner-Token|LEEWAY_AGENT_LEE_OWNER_TOKEN/);
  assert.doesNotMatch(source, /URLSearchParams\(location\.search\).*runtime/);
  assert.doesNotMatch(source, /127\.0\.0\.1:8770/);
  assert.match(source, /credentials:\s*'include'/);
});

test('admitted catalog and explicit voice verification', () => {
  assert.match(source, /item\.approved !== true && item\.admitted !== true/);
  assert.match(source, /VOICE_SELECTION_NOT_VERIFIED/);
  assert.match(source, /RUNTIME_VOICE_CONSUMPTION_UNVERIFIED/);
  assert.match(source, /allowFallback:\s*false/);
  assert.match(source, /VOICE_FALLBACK_DETECTED/);
});

test('shared voice authority with CSRF and readback', () => {
  assert.match(source, /\/api\/agent-lee\/selection\/session/);
  assert.match(source, /X-LeeWay-CSRF/);
  assert.match(source, /SHARED_VOICE_READBACK_MISMATCH/);
});

test('transcription, vision and teardown are bounded rather than claimed', () => {
  assert.match(source, /\/api\/agent-lee\/transcribe/);
  assert.match(source, /\/api\/agent-lee\/vision/);
  assert.match(source, /beforeunload/);
  assert.match(source, /audibility unconfirmed/);
});
