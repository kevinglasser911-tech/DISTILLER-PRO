from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
s=(root/'web_source.html').read_text()
i=s.index('function parseBrowserManifest131(')
j=s.index('function browserOtaControls131(',i)
js=s[i:j]+r'''
const assert=require('node:assert/strict');
const m={schema:1,project:'DISTILLER PRO',board:'ESP32-C3',channel:'stable',version:'1.1.32',size:1900000,sha256:'a'.repeat(64),file:'DISTILLER-PRO-V1.1.32-C3.bin'};
assert.equal(parseBrowserManifest131(m).version,'V1.1.32-C3');
for(const change of [{board:'ESP8266'},{channel:'beta'},{file:'../factory.bin'},{file:'https://elsewhere.test/a.bin'},{sha256:''},{size:4194304},{version:'1.1.32-beta'},{schema:2}])assert.throws(()=>parseBrowserManifest131({...m,...change}));
console.log('PASS: strict browser OTA manifest; wrong board, channel, path, digest and size rejected');
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'manifest.js';p.write_text(js);subprocess.run(['node',str(p)],check=True)
ota=(root/'ota_update.h').read_text()
assert 'mbedtls_sha256_update(&otaSha131,u.buf,u.currentSize)' in ota
assert 'strcmp(otaScan.result(),otaExpectedVersion131)||!otaDigestFinish131()' in ota
assert '(!otaShaActive131||otaVerified131)' in ota
assert 'otaClearDigest131();' in ota
assert 'if(!otaPowerFresh())' in ota
assert "onlineAction30('check')" not in s and "onlineAction30('install'" not in s
assert 'X-OTA-SHA256' in s and 'X-OTA-Version' in s
print('PASS: browser download uses local guarded OTA, streamed SHA/version checks before commit (source checks)')
