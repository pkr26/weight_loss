import { checkSessionStatus } from './session_status.ts';
const now = 1796040000000;
const subject = 'c9f8e875-5b7c-47f2-99eb-f95efc4c827e';
const sessionId = '71a9c768-17a9-4e5f-a761-8525ac83aceb';
const sentinel = 'PRIVATE_SESSION_CANARY_53873';
const identity = Object.freeze({subject,sessionId});
const live = () => ({subject,sessionId,accountStatus:'active',sessionStatus:'active',expiresAtMs:now+1});
let lastRequest:unknown;
function repo(value:unknown) { return { lookup(request:unknown) { lastRequest=request; return Promise.resolve(value); } }; }
let generic:string | undefined;
async function rejected(label:string, value:unknown, clock:()=>number=()=>now, id:unknown=identity) {
 try { await checkSessionStatus(id as never, repo(value) as never,clock); throw new Error('ACCEPTED '+label); }
 catch (e) {
  if(e instanceof Error && e.message==='ACCEPTED '+label) throw e;
  if(!(e instanceof Error)) throw new Error('Non-error rejection: '+label);
  const repr=String(e)+' '+String(e.stack)+' '+String(e.cause);
  if(repr.includes(sentinel) || repr.includes(subject) || repr.includes(sessionId) || e.cause!==undefined) throw new Error('Private error details: '+label);
  const fingerprint=e.name+':'+e.message;
  if(generic === undefined) generic=fingerprint;
  if(generic!==fingerprint) throw new Error('Non-generic error variation: '+label);
  console.log('PASS reject',label);
 }
}
const accepted=await checkSessionStatus(identity, repo(live()) as never,()=>now);
if(accepted.subject!==subject || accepted.sessionId!==sessionId || accepted.checkedAtMs!==now || accepted.kind!=='session_status_checked' || !Object.isFrozen(accepted) || Object.keys(accepted).sort().join(',')!=='checkedAtMs,kind,sessionId,subject') throw new Error('Wrong/nonminimal/mutable evidence');
if(JSON.stringify(lastRequest)!==JSON.stringify(identity)) throw new Error('Repository did not receive exact identity');
console.log('PASS accept exact active session before expiration');
for(const [label, patch] of [
 ['wrong subject',{subject:'11111111-1111-4111-8111-111111111111'}],
 ['wrong session',{sessionId:'22222222-2222-4222-8222-222222222222'}],
 ['revoked session',{sessionStatus:'revoked'}], ['expired session status',{sessionStatus:'expired'}],
 ['disabled account',{accountStatus:'disabled'}], ['deleted account',{accountStatus:'deleted'}],
 ['unknown session',{sessionStatus:'unknown'}], ['unknown account',{accountStatus:'unknown'}],
 ['expiry equal clock',{expiresAtMs:now}], ['expiry before clock',{expiresAtMs:now-1}],
 ['expiry string',{expiresAtMs:String(now+1)}], ['expiry fractional',{expiresAtMs:now+0.5}],
 ['expiry negative',{expiresAtMs:-1}], ['expiry infinite',{expiresAtMs:Infinity}],
 ['expiry unsafe integer',{expiresAtMs:Number.MAX_SAFE_INTEGER+1}],
 ['missing subject',{subject:undefined}], ['missing session',{sessionId:undefined}],
 ['missing account state',{accountStatus:undefined}], ['missing session state',{sessionStatus:undefined}],
 ['missing expiry',{expiresAtMs:undefined}], ['extra field',{privateData:sentinel}],
 ['subject type',{subject:{value:subject}}], ['session type',{sessionId:[] }],
 ['account type',{accountStatus:true}], ['session state type',{sessionStatus:{value:'active'}}],
] as [string,Record<string,unknown>][]) await rejected(label,{...live(),...patch});
for(const [label,value] of [['absent',null],['undefined',undefined],['boolean',true],['array',[]],['string',sentinel],['number',123]]) await rejected('repository '+label,value);
await rejected('clock equality after lookup',live(),()=>now+1);
await rejected('invalid NaN clock',live(),()=>NaN);
await rejected('invalid infinite clock',live(),()=>Infinity);
await rejected('negative clock',live(),()=>-1);
await rejected('fractional clock',live(),()=>now+0.1);
await rejected('unsafe clock',live(),()=>Number.MAX_SAFE_INTEGER+1);
await rejected('clock throwing private error',live(),()=>{throw new Error(sentinel)});
await rejected('expiry beyond supported time', {...live(),expiresAtMs:253402300800000});
const maxEvidence=await checkSessionStatus(identity,repo({...live(),expiresAtMs:253402300799999}) as never,()=>253402300799998);
if(maxEvidence.checkedAtMs!==253402300799998) throw new Error('Maximum valid expiry rejected');
console.log('PASS max valid expiry before boundary');
const nullProto=Object.assign(Object.create(null),live());
await checkSessionStatus(identity,repo(nullProto) as never,()=>now);
console.log('PASS valid null-prototype facts');
await rejected('invalid identity missing',live(),()=>now,{subject});
await checkSessionStatus({subject,sessionId,privateData:sentinel} as never,repo(live()) as never,()=>now);
if(JSON.stringify(lastRequest)!==JSON.stringify(identity)) throw new Error('Extra input identity leaked to repository');
console.log('PASS extra identity fields not forwarded');
const getterFacts=live();
Object.defineProperty(getterFacts,'accountStatus',{get(){throw new Error(sentinel)},enumerable:true});
await rejected('accessor fact',getterFacts);
const symbolFacts=Object.assign(live(),{[Symbol('synthetic')]:true});
await rejected('symbol field',symbolFacts);
const inheritedFacts=Object.assign(Object.create({private:sentinel}),live());
await rejected('inherited prototype',inheritedFacts);
const proxyFacts=new Proxy(live(),{ownKeys(){throw new Error(sentinel)}});
await rejected('throwing proxy',proxyFacts);
let time=now;
const delayed={async lookup() { time=now+1; return live(); }};
try { await checkSessionStatus(identity,delayed,()=>time); throw new Error('ACCEPTED late lookup'); }
catch(e) { if(e instanceof Error && e.message==='ACCEPTED late lookup') throw e; if(!(e instanceof Error) || e.name+':'+e.message!==generic || e.cause!==undefined) throw new Error('Delayed lookup failed with non-generic error'); }
console.log('PASS reject elapsed expiration during repository lookup');
for(const mode of ['throw','reject']) {
 const throwing={lookup() {if(mode==='throw')throw new Error(sentinel);return Promise.reject(new Error(sentinel));}};
 try {await checkSessionStatus(identity,throwing as never,()=>now);throw new Error('ACCEPTED repository failure');}
 catch(e) {if(e instanceof Error && e.message==='ACCEPTED repository failure')throw e; if(!(e instanceof Error) || String(e).includes(sentinel) || String(e.stack).includes(sentinel) || e.cause!==undefined || e.name+':'+e.message!==generic)throw new Error('Repository failure leaked details');}
 console.log('PASS reject safe repository',mode);
}
console.log('Independent session status suite passed');
