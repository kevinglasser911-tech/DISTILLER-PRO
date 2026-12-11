#!/usr/bin/env python3
from pathlib import Path
import gzip,hashlib,json,re
root=Path(__file__).resolve().parents[1]
raw=(root/'web_source.html').read_bytes()
h=(root/'distiller_pro_web_page.h').read_text(encoding='utf8')
blob=re.search(r'DISTILLER_PRO_WEB_PAGE_GZIP\[\] PROGMEM = \{(.*?)\};',h,re.S)
assert blob, 'Missing GZIP resource'
gz=bytes(int(x,16) for x in re.findall(r'0x([0-9A-Fa-f]{2})',blob.group(1)))
assert gzip.decompress(gz)==raw,'Actual firmware GZIP differs from HTML source'
info=re.search(r'DISTILLER_WEB_BUILD_INFO\[\] PROGMEM =\s*(".*?");',h,re.S)
assert info, 'Missing version info'
meta=json.loads(json.loads(info.group(1)))
assert meta['version']=='V1.1.27-beta.1' and meta['storedCopies']==1
assert meta['htmlSha256']==hashlib.sha256(raw).hexdigest()
assert meta['plainBytes']==len(raw) and meta['gzipBytes']==len(gz)
assert 'DISTILLER_PRO_WEB_PAGE[]' not in h
assert b'WEB V1.1.27-beta.1' in raw
assert b'System notification' not in raw
print('PASS: V1.1.27-beta.1, GZIP-only, all bytes and SHA256 match')
