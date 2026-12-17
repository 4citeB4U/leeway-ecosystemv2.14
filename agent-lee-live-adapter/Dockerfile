# LEX
# LEEWAY HEADER — DO NOT REMOVE
# REGION: LEEWAY.AGENT_LEE.RUNTIME.HOSTED_PACKAGE
# TAG: LEEWAY.AGENT_LEE.ORIGINAL_CARRIER.CONTAINER.V1
# WHAT = Package the original Agent Lee carrier for a device-independent host.
# WHY = Serve the website and tablet from the same governed process.
# WHO = LeeWay Industries; Lex (Codex) source contributor.
# WHERE = agent-lee-live-adapter/Dockerfile
# WHEN = 2026-12-17
# HOW = Pin the base image and canonical persona assets; retain runtime gates.
# LICENSE: Existing source terms unchanged. Official base image terms apply.
FROM node:22-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070
RUN apt-get update && apt-get install -y --no-install-recommends python3 curl ca-certificates
WORKDIR /opt/leeway/persona/Agent_Lee_Persona_System
RUN mkdir -p 01_SUPERIOR_PROMPT && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/01_SUPERIOR_PROMPT/Agent_Lee_Superior_Prompt.md' -o '01_SUPERIOR_PROMPT/Agent_Lee_Superior_Prompt.md' && echo '59cfeb04c2a0f4e8c239270880e56dde182075283735b98b919926c8b4f0ed17  01_SUPERIOR_PROMPT/Agent_Lee_Superior_Prompt.md' | sha256sum -c -
RUN mkdir -p 02_ENGINE && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/02_ENGINE/agentlee_persona_engine_v1_1.js' -o '02_ENGINE/agentlee_persona_engine_v1_1.js' && echo 'ae12211be58df2ba67d68f9c98dbb9ac6f0f7b259b8d080bd0ab972e48f948e6  02_ENGINE/agentlee_persona_engine_v1_1.js' | sha256sum -c -
RUN mkdir -p 03_POETRY && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/03_POETRY/agentlee_poetry_bank.js' -o '03_POETRY/agentlee_poetry_bank.js' && echo '3dae0e233297419f84bb0c43465b2413f8e45daaaa644738e4de658341ed7ef0  03_POETRY/agentlee_poetry_bank.js' | sha256sum -c -
RUN mkdir -p 04_LINGO && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/04_LINGO/agentlee_lingo_worker.js' -o '04_LINGO/agentlee_lingo_worker.js' && echo '9c93c415dd3100b554271a4b192001ec0a9db254cb6a64cad5d587e0ae66f985  04_LINGO/agentlee_lingo_worker.js' | sha256sum -c -
RUN mkdir -p 05_MANIFEST && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/05_MANIFEST/agentlee_persona_manifest.json' -o '05_MANIFEST/agentlee_persona_manifest.json' && echo 'd85204f7c1e50175324667d24c0c40770107e8e48069a2e063096f2c6ce47400  05_MANIFEST/agentlee_persona_manifest.json' | sha256sum -c -
RUN mkdir -p 06_HERITAGE && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/06_HERITAGE/agentlee_heritage_canon.json' -o '06_HERITAGE/agentlee_heritage_canon.json' && echo '3972b99b74f2c3abf751fb6dfc2518bc42619256ae01276c69bf0d9acb6f2607  06_HERITAGE/agentlee_heritage_canon.json' | sha256sum -c -
RUN mkdir -p 06_HERITAGE && curl -fsSL --retry 3 'https://raw.githubusercontent.com/4citeB4U/LeeWay-Standards/e6f6b66c5c0a132fb607f643abe420c2af341174/Agent_Lee_Persona_System/06_HERITAGE/agentlee_heritage_canon.md' -o '06_HERITAGE/agentlee_heritage_canon.md' && echo '27bcfabee0ae9cb478cf0cef4ea48939be07f4e1396a54b7f756dced6baecb44  06_HERITAGE/agentlee_heritage_canon.md' | sha256sum -c -
WORKDIR /app
COPY server.py persona_binding.py persona_execution.py persona_modules_bridge.cjs context_orchestrator.py model_matrix.py hosted_binding.py public_chat.py public_voice.py /app/
RUN mkdir -p /app/audio && chown node:node /app /app/audio
ENV LEEWAY_PERSONA_ROOT=/opt/leeway/persona/Agent_Lee_Persona_System \
    LEEWAY_AGENT_LEE_HOST=0.0.0.0 \
    PORT=8770 \
    PYTHONDONTWRITEBYTECODE=1
USER node
EXPOSE 8770
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 CMD python3 -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8770')+'/health',timeout=3).close()"
CMD ["python3", "server.py"]
