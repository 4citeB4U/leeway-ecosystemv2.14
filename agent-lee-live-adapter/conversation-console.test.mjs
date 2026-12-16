/*
LEEWAY HEADER — DO NOT REMOVE
REGION: LEEWAY.AGENT_LEE.CONVERSATION_CONSOLE.TESTS
TAG: LEEWAY.AGENT_LEE.CONTINUOUS_CONVERSATION.CONTRACT.TESTS.V2
WHAT = Exact contract tests for the repaired continuous Agent Lee conversation console.
WHY = Review 7788378181: owner CSRF, revision/tuning contract, epoch fencing, no-fallback synthesis, VAD barge-in.
WHO = OpenCode outside contributor under LeeWay Standards.
WHERE = agent-lee-live-adapter/conversation-console.test.mjs.
WHEN = 2026-12-16.
HOW = Exact source assertions; no browser, ASR or audio claim.
LICENSE: Existing LeeWay source terms remain unchanged.
*/
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const source = fs.readFileSync(new URL('./conversation-console.html', import.meta.url), 'utf8');

test('original Voice Fabric SDK and realtime session engine', () => {
  assert.match(source, /createLeeWayVoice/);
  assert.match(source, /RealtimeVoiceSession/);
  assert.match(source, /realtime-voice-session\.mjs/);
});

test('original shared publication contract with CSRF, revision and tuning', () => {
  assert.match(source, /X-LeeWay-Owner-CSRF/);
  assert.match(source, /expectedRevision/);
  assert.match(source, /recordRevision/);
  assert.match(source, /sharedVoicePackageIds/);
  assert.match(source, /approve:\s*true/);
  assert.match(source, /credentials:\s*'same-origin'/);
  assert.match(source, /cache:\s*'no-store'/);
});

test('epoch fencing and cancellation propagation', () => {
  assert.match(source, /signal:\s*context\.signal/);
  assert.match(source, /context\.isCurrent\(\)/);
  assert.match(source, /epochAtStart/);
  assert.match(source, /late response discarded by generation epoch fence/);
  assert.match(source, /turnId/);
});

test('no fallback enforced before synthesis and playback measured separately', () => {
  assert.match(source, /allowFallback:\s*false/);
  assert.match(source, /VOICE_NOT_VERIFIED_BEFORE_SYNTHESIS/);
  assert.match(source, /RUNTIME_VOICE_CONSUMPTION_UNVERIFIED/);
  assert.match(source, /selfTest\(\{\s*audible:\s*true\s*\}\)/);
  assert.match(source, /Synthesis dispatch is not proof of audible playback/);
});

test('natural listening, VAD barge-in and bounded ordered ASR', () => {
  assert.doesNotMatch(source, /setTimeout\(\(\) => recorder\.stop\(\), 4000\)/);
  assert.match(source, /recorder\.start\(250\)/);
  assert.match(source, /echoCancellation:\s*true/);
  assert.match(source, /audioSequence/);
  assert.match(source, /pendingAudio >= 16/);
  assert.match(source, /asr\.vadStarted/);
  assert.match(source, /natural barge-in/);
  assert.match(source, /\/api\/agent-lee\/asr/);
});

test('no embedded protected owner token or arbitrary runtime URL', () => {
  assert.doesNotMatch(source, /X-LeeWay-CSRF/);
  assert.doesNotMatch(source, /X-LeeWay-Owner-Token|OWNER_HEADER|127\.0\.0\.1:8770|URLSearchParams\(location\.search\)/);
});
