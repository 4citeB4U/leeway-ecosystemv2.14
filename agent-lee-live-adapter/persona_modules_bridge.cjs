/*
LEEWAY HEADER — DO NOT REMOVE
REGION: LEEWAY.AGENT_LEE.RUNTIME.PERSONA_MODULE_BRIDGE
TAG: LEEWAY.AGENT_LEE.CANONICAL_PERSONA_EXECUTION_BRIDGE.V1
5WH:
WHAT = Executable bridge to the original canonical Persona Engine, Poetry Bank and Lingo Worker modules.
WHY = Prove behavioral module execution rather than file presence in the Agent Lee runtime.
WHO = OpenCode outside contributor under Creator/Human Authority and LeeWay Standards; host bridge only.
WHERE = agent-lee-live/persona_modules_bridge.cjs.
WHEN = 2026-12-16.
HOW = Verify pinned SHA-256 identities, require original CommonJS modules, execute bounded commands, return structured JSON.
LICENSE: Existing LeeWay source terms remain unchanged.
*/
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root = process.argv[2];
const command = process.argv[3];
let payload = {};
try { payload = JSON.parse(process.argv[4] || '{}'); } catch { payload = {}; }

const modules = {
  engine: path.join(root, '02_ENGINE', 'agentlee_persona_engine_v1_1.js'),
  poetry: path.join(root, '03_POETRY', 'agentlee_poetry_bank.js'),
  lingo: path.join(root, '04_LINGO', 'agentlee_lingo_worker.js'),
};
const expected = {
  engine: process.env.LEEWAY_EXPECTED_ENGINE_SHA || '',
  poetry: process.env.LEEWAY_EXPECTED_POETRY_SHA || '',
  lingo: process.env.LEEWAY_EXPECTED_LINGO_SHA || '',
};
const sha = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
for (const key of Object.keys(modules)) {
  if (!expected[key] || sha(modules[key]) !== expected[key]) {
    process.stdout.write(JSON.stringify({ ok: false, error: 'PERSONA_MODULE_HASH_MISMATCH', module: key, sha256: sha(modules[key]) }));
    process.exit(2);
  }
}

(async () => {
  const engine = require(modules.engine);
  const poetry = require(modules.poetry);
  const lingo = require(modules.lingo);
  let result;
  if (command === 'engine.respond') {
    result = engine.respond(payload.schemaType, payload.stateValue, payload.context || {}, payload.opts || {});
  } else if (command === 'engine.state') {
    result = engine.getPersonalityState();
  } else if (command === 'poetry.keys') {
    result = { keys: poetry.keys() };
  } else if (command === 'poetry.get') {
    result = { key: payload.key, templates: poetry.get(payload.key) };
  } else if (command === 'lingo.exports') {
    result = { exports: Object.keys(lingo) };
  } else {
    process.stdout.write(JSON.stringify({ ok: false, error: 'PERSONA_MODULE_COMMAND_INVALID', command }));
    process.exit(3);
  }
  process.stdout.write(JSON.stringify({
    ok: true,
    command,
    source: '4citeB4U/LeeWay-Standards@e6f6b66c5c0a132fb607f643abe420c2af341174',
    moduleSha256: { engine: sha(modules.engine), poetry: sha(modules.poetry), lingo: sha(modules.lingo) },
    result,
  }));
})().catch((error) => {
  process.stdout.write(JSON.stringify({ ok: false, error: 'PERSONA_MODULE_EXECUTION_FAILED', message: String(error && error.message || error) }));
  process.exit(4);
});
