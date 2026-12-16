/*
LEEWAY HEADER — DO NOT REMOVE
REGION: LEEWAY.AGENT_LEE.CONVERSATION_CONSOLE.TESTS
TAG: LEEWAY.AGENT_LEE.CONTINUOUS_CONVERSATION.TESTS.V1
WHAT = Contract tests for the continuous Agent Lee conversation console.
WHY = Verify no fixed recording window, no split Ask/Speak cycle and original realtime session binding.
WHO = OpenCode outside contributor under LeeWay Standards.
WHERE = agent-lee-live-adapter/conversation-console.test.mjs.
WHEN = 2026-12-16.
HOW = Exact source assertions; no browser or audio claim.
LICENSE: Existing LeeWay source terms remain unchanged.
*/
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const source = fs.readFileSync(new URL('./conversation-console.html', import.meta.url), 'utf8');

test('uses original Voice Fabric SDK and realtime session engine', () => {
  assert.match(source, /createLeeWayVoice/);
  assert.match(source, /RealtimeVoiceSession/);
  assert.match(source, /realtime-voice-session\.mjs/);
});

test('no fixed four-second recording or split Ask-Speak cycle', () => {
  assert.doesNotMatch(source, /setTimeout\(\(\) => recorder\.stop\(\), 4000\)/);
  assert.match(source, /recorder\.start\(250\)/);
  assert.doesNotMatch(source, /id="ask"/);
  assert.doesNotMatch(source, /id="live"/);
});

test('continuous turn flow with ASR and interruption', () => {
  assert.match(source, /transcript\.final/);
  assert.match(source, /turn\.user\.final/);
  assert.match(source, /turn\.assistant\.final/);
  assert.match(source, /session\.interrupt\('user barge-in'\)/);
  assert.match(source, /\/api\/agent-lee\/asr/);
  assert.match(source, /history\.push/);
});

test('authenticated same-origin transport without embedded secrets', () => {
  assert.match(source, /credentials:\s*'include'/);
  assert.doesNotMatch(source, /X-LeeWay-Owner-Token|OWNER_HEADER|127\.0\.0\.1:8770/);
  assert.match(source, /SHARED_VOICE_READBACK_MISMATCH/);
  assert.match(source, /VOICE_FALLBACK_DETECTED/);
});
