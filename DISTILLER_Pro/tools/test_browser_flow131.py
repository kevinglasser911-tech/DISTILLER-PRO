from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
s=(root/'web_source.html').read_text()
fragment=s[s.index('// Browser OTA: HTTPS catalog'):s.index('const personalIds=')]
mock=r'''
const assert=require('node:assert/strict'),{createHash}=require('node:crypto');
Object.defineProperty(globalThis,'crypto',{value:undefined,configurable:true});
const nodes=new Map();
const $=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',hidden:false,disabled:false});return nodes.get(id)};
let otaUploading=false,restartExpectedUntil=0,apiTail=Promise.resolve(),posted=0,committed=0,power=true,installed='V1.1.31-C3',scheduled=false;
const valid=new Uint8Array(32768);valid.set([0xe9,1]);valid[12]=5;valid.set([0x32,0x54,0xcd,0xab],32);
valid.set(new TextEncoder().encode('DISTILLER_FW_VERSION:V1.1.32-C3\x00'),64);
const sha=createHash('sha256').update(valid).digest('hex');
let payload=valid,manifest={schema:1,project:'DISTILLER PRO',board:'ESP32-C3',channel:'stable',version:'1.1.32',file:'DISTILLER-PRO-V1.1.32-C3.bin',size:valid.length,sha256:sha,changelog:'Test'};
const apiFetch=async url=>{assert(['/api/ota','/api/ota?prepare=1'].includes(url));return Response.json({version:installed,capacity:1966080,idle:true,storageReady:true,networkOwner:0,powerOk:power,powerFresh:power,recovery:false,bootId:1})};
const nativeFetch=async (url,options)=>{assert.equal(options.credentials,'omit');assert.equal(options.redirect,'error');if(url===onlineBase131+'manifest.json')return Response.json(manifest);assert.equal(url,onlineBase131+manifest.file);return new Response(payload)};
const otaVersionOrder=(a,b)=>{if(!/^V1\.\d+\.\d+-C3$/.test(a)||!/^V1\.\d+\.\d+-C3$/.test(b))return null;const x=a.match(/\d+/g).map(Number),y=b.match(/\d+/g).map(Number);for(let i=0;i<3;i++)if(x[i]!==y[i])return Math.sign(x[i]-y[i]);return 0};
const otaPreflightError=()=>'',confirm=()=>true,pollRegister118=()=>{},openSetting271=()=>{},verifyOta283=async()=>{},localStorage={setItem(){}};
const realTimeout=setTimeout;const setTimer=(fn,ms)=>{if(ms===7000){scheduled=true;return 0;}return realTimeout(fn,ms)};
globalThis.setTimeout=setTimer;
class XMLHttpRequest {
 constructor(){this.headers={};this.upload={};}
 open(method,path){assert.equal(method,'POST');assert.equal(path,'/api/ota');}
 setRequestHeader(k,v){this.headers[k]=v;}
 async send(body){posted++;try{
  assert.equal(this.headers['X-OTA-Request'],'1');assert.equal(this.headers['X-OTA-Version'],'V1.1.32-C3');assert.equal(this.headers['X-OTA-SHA256'],sha);assert.equal(this.headers['X-OTA-Size'],String(valid.length));assert.equal(this.headers['X-OTA-Older'],undefined);
  const bytes=new Uint8Array(await body.get('firmware').arrayBuffer());
  const ok=createHash('sha256').update(bytes).digest('hex')===sha;
  if(ok)committed++;this.status=ok?200:400;this.responseText=JSON.stringify({ok,message:ok?'OK':'SHA-256 не совпадает'});this.onload();
 }catch(e){this.onerror();}}
}
'''
# Avoid shadowing global setTimeout recursion.
mock=mock.replace('const realTimeout=setTimeout;','const realTimeout=globalThis.setTimeout;')
tests=r'''
(async()=>{
 await $('onlineCheck').onclick();assert.equal($('onlineVersion').textContent,'V1.1.32-C3');assert.equal($('onlineInstall').disabled,false);
 power=false;await $('onlineInstall').onclick();assert.equal(posted,0);assert.match($('onlineNotice').textContent,/питание/i);
 power=true;payload=valid.slice(0,-1);await $('onlineInstall').onclick();assert.equal(posted,0);assert.match($('onlineNotice').textContent,/Размер BIN/);
 payload=valid.slice();payload[1000]^=1;await $('onlineInstall').onclick();assert.equal(posted,1);assert.equal(committed,0);assert.equal(otaUploading,false);assert.match($('onlineNotice').textContent,/SHA-256/);
 payload=valid.slice();payload[64]^=1;await $('onlineInstall').onclick();assert.equal(posted,1);assert.match($('onlineNotice').textContent,/Версия BIN/);
 installed='V1.1.32-C3';await $('onlineCheck').onclick();assert.equal($('onlineInstall').disabled,true);await $('onlineInstall').onclick();assert.equal(posted,1);
 installed='V1.1.31-C3';payload=valid;await $('onlineCheck').onclick();await $('onlineInstall').onclick();assert.equal(posted,2);assert.equal(committed,1);assert.equal(scheduled,true);assert.match($('onlineNotice').textContent,/SHA-256 проверена/);
 console.log('PASS: mocked browser flow on HTTP without Web Crypto; power, truncated file, marker, digest mismatch, current version, successful upload and reboot confirmation');
})().catch(e=>{console.error(e);process.exitCode=1;});
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'flow.js';p.write_text(mock+fragment+tests);subprocess.run(['node',str(p)],check=True)
