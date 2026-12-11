#!/usr/bin/env python3
"""Generate the single PROGMEM GZIP web resource from canonical HTML."""
from pathlib import Path
import json,hashlib,gzip
root=Path(__file__).resolve().parents[1]
source=root/'web_source.html'
raw=source.read_bytes()
gz=gzip.compress(raw,mtime=0,compresslevel=9)
sha=hashlib.sha256(raw).hexdigest()
meta={'version':'V1.1.28-beta.1','storedCopies':1,'plainBytes':len(raw),'gzipBytes':len(gz),'htmlSha256':sha}
lines=['  '+', '.join('0x%02X'%c for c in gz[i:i+16])+',' for i in range(0,len(gz),16)]
h='#pragma once\n#include <Arduino.h>\n// Source: web_source.html; one GZIP resource in flash.\nstatic const uint8_t DISTILLER_PRO_WEB_PAGE_GZIP[] PROGMEM = {\n'+'\n'.join(lines)+'\n};\nstatic const char DISTILLER_WEB_BUILD_INFO[] PROGMEM = '+json.dumps(json.dumps(meta,ensure_ascii=False,separators=(',',':')),ensure_ascii=False)+';\n'
h+='static const char DISTILLER_WEB_ETAG[] = '+json.dumps('"'+sha+'"')+';\n'
(root/'distiller_pro_web_page.h').write_text(h,encoding='utf8')
print('WEB V1.1.28-beta.1',len(raw),'bytes HTML /',len(gz),'bytes GZIP; sha256:',sha)
