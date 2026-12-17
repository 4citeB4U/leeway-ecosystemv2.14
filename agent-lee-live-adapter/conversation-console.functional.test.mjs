/* LEEWAY HEADER — DO NOT REMOVE
REGION: LEEWAY.AGENT_LEE.CONVERSATION.CONTRACT_EXECUTION
TAG: DIRECTIVE061.CONVERSATION.FUNCTIONAL.V1
WHO: ChatGPT outside support, Creator-authorized OpenCode handoff.
WHAT: Execute the actual console script and original pinned realtime session engine.
WHEN: 2026-12-16. WHERE: Agent Lee adapter PR #7.
WHY: Catch behavioral defects missed by source assertions.
HOW: Node VM with browser and provider fixtures, real original session/reducer module.
BOUNDARY: No real browser, inference, microphone, voice synthesis or audible playback.
*/
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import vm from 'node:vm';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const root=process.env.LEEWAY_TEST_VOICE_ROOT;
if(!root)throw Error('PINNED_VOICE_ROOT_REQUIRED');
const original=await import(pathToFileURL(resolve(root,'src/realtime-voice-session.mjs')).href);
const html=await fs.readFile(new URL('./conversation-console.html',import.meta.url),'utf8');
const script=html.match(/<script type="module">([\s\S]*?)<\/script>/)[1].replace(/^import .*;\s*$/gm,'');
const tuning={pace:1,pitch:0,bass:0,warmth:0,presence:0,air:0,highpass:40,deEss:0,noiseReduction:0,compression:1,gain:0};
const wait=async predicate=>{for(let i=0;i<200;i++){if(predicate())return;await new Promise(r=>setTimeout(r,5));}throw Error('FIXTURE_WAIT_EXPIRED');};
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject};};
async function fixture(options={}){
 const nodes=new Map(),asks=[],speeches=[],audio=[],posts=[],stopped=[],listeners={};
 const node=id=>{if(!nodes.has(id))nodes.set(id,{value:'',textContent:'',innerHTML:'',appendChild(){},addEventListener(){}});return nodes.get(id)};
 let selection='approved-voice',revision='a'.repeat(64),sdkVoice='',stopCount=0,recorded,session;
 const record=()=>({voicePackageId:selection,sharedVoicePackageIds:['approved-voice'],recordRevision:revision,csrf:'fixture-only',tuning:{...tuning}});
 const voice={connect:async()=>{},on(){},selectVoice:async id=>{sdkVoice=id;},prepare:async()=>{},status:async()=>({selectedVoiceId:sdkVoice}),speak:async(text,opts)=>{speeches.push({text,opts});await options.speak?.();return {};},stop:async()=>{stopCount++;},selfTest:async()=>({fixture:true})};
 const fetch=async(path,opts={})=>{
   if(path==='/readiness')return Response.json({fixture:true});
   if(path==='/api/agent-lee/selection/session')return Response.json(record());
   if(path==='/api/agent-lee/selection'){posts.push(JSON.parse(opts.body));revision='b'.repeat(64);return Response.json(record());}
   if(path==='/ask'){const b=JSON.parse(opts.body);asks.push({body:b,signal:opts.signal});return Response.json(await (options.ask?.(b,opts)??{answer:'reply '+b.question,turnId:b.turnId,sessionId:b.sessionId}));}
   if(path==='/api/agent-lee/asr'){const b=opts.body;const seq=Number(b.get('sequence'));audio.push(seq);return Response.json(await (options.asr?.(seq,b,opts)??{sequence:seq,sessionId:b.get('sessionId')}));}
   throw Error('unexpected route '+path);
 };
 class Recorder{static isTypeSupported(){return true;}constructor(stream,o){this.mimeType=o.mimeType;this.state='inactive';recorded=this;}start(){this.state='recording';}stop(){this.state='inactive';}}
 class Session extends original.RealtimeVoiceSession{constructor(o){super(o);session=this;}}
 const ctx=vm.createContext({createLeeWayVoice:()=>voice,RealtimeVoiceSession:Session,TranscriptReducer:original.TranscriptReducer,crypto:globalThis.crypto,document:{getElementById:node,createElement:()=>({})},fetch,Response,FormData,Blob,AbortController,DOMException,MediaRecorder:Recorder,navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop:()=>stopped.push(true)}]})}},addEventListener:(n,f)=>listeners[n]=f,console,setTimeout,clearTimeout});
 await new vm.Script('(async()=>{'+script+'\n})()').runInContext(ctx);
 const send=async text=>{node('textInput').value=text;await node('sendText').onclick();};
 const chunk=()=>recorded.ondataavailable({data:new Blob(['fixture'],{type:'audio/webm'})});
 return {nodes,node,asks,speeches,audio,posts,stopped,send,chunk,session,start:()=>node('start').onclick(),stop:()=>node('stop').onclick(),interrupt:()=>node('interrupt').onclick(),stops:()=>stopCount};
}
test('actual console accepts changed publication revision and performs two distinct turns',async()=>{
 const f=await fixture();
 await f.send('first');await wait(()=>f.speeches.length===1&&f.node('turnState').textContent.includes('synthesis dispatched'));
 await f.send('second');await wait(()=>f.speeches.length===2&&f.node('turnState').textContent.includes('synthesis dispatched'));
 assert.equal(f.posts[0].expectedRevision,'a'.repeat(64));
 assert.equal(f.asks[1].body.history.length,3);
 assert.equal(f.asks[1].body.history[1].text,'reply first');
 assert.notEqual(f.asks[0].body.turnId,f.asks[1].body.turnId);
 assert.ok(f.speeches.every(x=>x.opts.allowFallback===false));
 await f.stop();
});
test('duplicate finalized transcript cannot start duplicate generation',async()=>{
 const f=await fixture();await f.start();
 const frame=()=>f.session.frame('transcript.final',{text:'once',segmentId:'same',revision:1});
 await f.session.dispatch(frame());await wait(()=>f.speeches.length===1);
 await f.session.dispatch(frame());await wait(()=>!f.session.processing);
 assert.equal(f.asks.length,1);await f.stop();
});
test('audio ingress is serialized, response identity checked and tracks released',async()=>{
 const gate=deferred();const f=await fixture({asr:async(seq,b)=>{if(seq===1)await gate.promise;return {sequence:seq,sessionId:b.get('sessionId')};}});
 await f.start();f.chunk();f.chunk();await wait(()=>f.audio.length===1);
 assert.deepEqual(f.audio,[1]);gate.resolve();await wait(()=>f.audio.length===2);
 assert.deepEqual(f.audio,[1,2]);await f.stop();assert.equal(f.stopped.length,1);
});
test('VAD uses emergency interruption while generation is waiting; stale answer is fenced',async()=>{
 const gate=deferred();const f=await fixture({ask:()=>gate.promise,asr:(seq,b)=>({sequence:seq,sessionId:b.get('sessionId'),vadStarted:true})});
 await f.start();await f.send('interrupt me');await wait(()=>f.asks.length===1);
 f.chunk();await wait(()=>f.asks[0].signal.aborted&&f.stops()>0);
 gate.resolve({answer:'stale response',turnId:f.asks[0].body.turnId});
 await wait(()=>!f.session.processing);assert.equal(f.speeches.length,0);
 assert.ok(!f.node('transcript').textContent.includes('stale response'));await f.stop();
});
test('wrong ASR response sequence stops capture instead of silently dropping audio',async()=>{
 const f=await fixture({asr:(seq,b)=>({sequence:seq+1,sessionId:b.get('sessionId')})});
 await f.start();f.chunk();await wait(()=>f.session.closed);assert.equal(f.stopped.length,1);assert.equal(f.asks.length,0);
});
