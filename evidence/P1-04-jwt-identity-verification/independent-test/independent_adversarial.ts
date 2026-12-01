import { verifyIdentity } from './verify_identity.ts';

const te = new TextEncoder();
const issuer = 'https://auth.example.invalid/synthetic';
const audience = 'authenticated';
const now = new Date('2026-11-30T12:00:00.000Z');
const subject = 'c9f8e875-5b7c-47f2-99eb-f95efc4c827e';
const sessionId = '71a9c768-17a9-4e5f-a761-8525ac83aceb';
const sentinel = 'PRIVATE_CANARY_NEVER_LOG_74ca9';
const keys = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
const otherKeys = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
const config = { publicKey: keys.publicKey, issuer, audience, now };
const defaults = { iss: issuer, aud: audience, exp: Math.floor(now.getTime()/1000)+60, sub: subject, session_id: sessionId };
function b64(data: Uint8Array): string { return btoa(String.fromCharCode(...data)).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,''); }
async function sign(header: string, payload: string, key: CryptoKey = keys.privateKey): Promise<string> {
 const p = b64(te.encode(header))+'.'+b64(te.encode(payload));
 const signature = await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},key,te.encode(p));
 return p+'.'+b64(new Uint8Array(signature));
}
async function good(label: string, token: string, conf = config) {
 const v = await verifyIdentity(token, conf);
 if(v.subject !== subject || v.sessionId !== sessionId || Object.keys(v).sort().join(',') !== 'sessionId,subject' || !Object.isFrozen(v)) throw new Error(label+' returned wrong or nonminimal identity');
 console.log('PASS accept', label);
}
async function bad(label: string, token: string, conf = config) {
 try { await verifyIdentity(token, conf); throw new Error('ACCEPTED '+label); }
 catch(e) {
  if (e instanceof Error && e.message === 'ACCEPTED '+label) throw e;
  if (!(e instanceof Error) || e.name !== 'InvalidIdentityTokenError' || e.message !== 'Invalid identity token.' || e.cause !== undefined) throw new Error('Non-generic error: '+label);
  const details = String(e)+' '+String((e as Error)?.stack)+' '+String((e as Error & {cause?:unknown})?.cause);
  if(details.includes(sentinel) || details.includes(token) && token.length>20) throw new Error('Sensitive error leak: '+label);
  console.log('PASS reject',label);
 }
}
const head = JSON.stringify({alg:'ES256',typ:'JWT'});
const payload=(patch: Record<string,unknown>={}) => JSON.stringify({...defaults,...patch});
await good('valid generated P-256 signature',await sign(head,payload()));
await good('valid bounded audience array',await sign(head,payload({aud:[audience,...Array(31).fill('other')]})));
await bad('too many audiences',await sign(head,payload({aud:[audience,...Array(32).fill('other')]})));
await bad('mixed audience types',await sign(head,payload({aud:[audience,4]})));
await bad('future issued at',await sign(head,payload({iat:Math.floor(now.getTime()/1000)+1})));
await good('not before at boundary',await sign(head,payload({nbf:Math.floor(now.getTime()/1000)})));
await good('issued at boundary',await sign(head,payload({iat:Math.floor(now.getTime()/1000)})));
await bad('wrong signing key',await sign(head,payload(),otherKeys.privateKey));
await bad('alg none',await sign(JSON.stringify({alg:'none',typ:'JWT'}),payload()));
await bad('HS256 confusion',await sign(JSON.stringify({alg:'HS256',typ:'JWT'}),payload()));
const pubBytes=await crypto.subtle.exportKey('spki',keys.publicKey);
const hmacKey=await crypto.subtle.importKey('raw',pubBytes,{name:'HMAC',hash:'SHA-256'},false,['sign']);
const hsInput=b64(te.encode(JSON.stringify({alg:'HS256',typ:'JWT'})))+'.'+b64(te.encode(payload()));
const hsSignature=await crypto.subtle.sign('HMAC',hmacKey,te.encode(hsInput));
await bad('HMAC signed with public key as secret',hsInput+'.'+b64(new Uint8Array(hsSignature)));
await bad('RS256 confusion',await sign(JSON.stringify({alg:'RS256',typ:'JWT'}),payload()));
await bad('missing alg',await sign('{"typ":"JWT"}',payload()));
await bad('duplicate alg',await sign('{"typ":"JWT","alg":"HS256","alg":"ES256"}',payload()));
await bad('escaped duplicate alg',await sign('{"typ":"JWT","alg":"ES256","\\u0061lg":"ES256"}',payload()));
await bad('unknown critical header',await sign('{"typ":"JWT","alg":"ES256","crit":["unknown"],"unknown":true}',payload()));
await bad('unencoded payload header',await sign('{"typ":"JWT","alg":"ES256","b64":false,"crit":["b64"]}',payload()));
for (const [label, patch] of [
 ['wrong issuer',{iss:issuer+'/wrong'}], ['wrong audience',{aud:'other'}],
 ['expired',{exp:Math.floor(now.getTime()/1000)-1}], ['boundary expiration',{exp:Math.floor(now.getTime()/1000)}],
 ['future nbf',{nbf:Math.floor(now.getTime()/1000)+60}],
 ['missing subject',{sub:undefined}], ['empty subject',{sub:''}], ['wrong subject type',{sub:123}],
 ['missing session',{session_id:undefined}], ['empty session',{session_id:''}], ['wrong session type',{session_id:123}],
 ['missing expiry',{exp:undefined}], ['string expiry',{exp:'9999999999'}], ['fractional expiry',{exp:1796040060.5}], ['unsafe expiry',{exp:9007199254740992}],
 ['noncanonical subject',{sub:subject.toUpperCase()}], ['noncanonical session',{session_id:sessionId.toUpperCase()}], ['future exp with negative nbf',{nbf:-1}], ['fractional iat',{iat:123.4}],
 ['private canary issuer',{iss:sentinel}], ['private canary subject',{sub:sentinel}],
] as [string,Record<string,unknown>][]) await bad(label,await sign(head,payload(patch)));
for (const [label, suffix] of [['LF','\n'],['CR','\r'],['CRLF','\r\n'],['line separator','\u2028'],['paragraph separator','\u2029']]) {
 await bad('subject trailing '+label,await sign(head,payload({sub:subject+suffix})));
 await bad('session trailing '+label,await sign(head,payload({session_id:sessionId+suffix})));
}
const rawPayload=payload();
await bad('duplicate subject',await sign(head,rawPayload.slice(0,-1)+',"sub":"'+subject+'"}'));
await bad('escaped duplicate session',await sign(head,rawPayload.slice(0,-1)+',"session_\\u0069d":"'+sessionId+'"}'));
await bad('duplicate nested keys',await sign(head,rawPayload.slice(0,-1)+',"metadata":{"a":1,"a":2}}'));
await bad('nonfinite number',await sign(head,rawPayload.slice(0,-1)+',"metadata":1e9999}'));
await bad('unpaired surrogate',await sign(head,rawPayload.slice(0,-1)+',"metadata":"\\ud800"}'));
await bad('extra compact segment',(await sign(head,payload()))+'.x');
await bad('missing signature',b64(te.encode(head))+'.'+b64(te.encode(payload()))+'.');
await bad('malformed compact string',sentinel);
await bad('oversized token',sentinel.repeat(1000));
const original=await sign(head,payload());
const parts=original.split('.'); parts[2]=(parts[2][0]==='A'?'B':'A')+parts[2].slice(1);
await bad('signature alteration',parts.join('.'));
await bad('signature padding',original+'=');
const alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
const end=original.at(-1)!;
const equivalent=alphabet[alphabet.indexOf(end)+1];
if ((alphabet.indexOf(end) & 3) !== 0) throw new Error('Unexpected canonical signature encoding');
await bad('noncanonical unused signature bits',original.slice(0,-1)+equivalent);
await bad('configuration issuer mismatch',await sign(head,payload()),{...config,issuer:issuer+'/wrong'});
await bad('configuration audience mismatch',await sign(head,payload()),{...config,audience:'wrong'});
await bad('configuration wrong public key',await sign(head,payload()),{...config,publicKey:otherKeys.publicKey});
await bad('private key configuration',await sign(head,payload()),{...config,publicKey:keys.privateKey});
await bad('invalid clock',await sign(head,payload()),{...config,now:new Date(NaN)});
await bad('negative clock',await sign(head,payload()),{...config,now:new Date(-1)});
await bad('empty issuer configuration',await sign(head,payload()),{...config,issuer:''});
await bad('empty audience configuration',await sign(head,payload()),{...config,audience:''});
console.log('Independent adversarial generated-key suite passed');
