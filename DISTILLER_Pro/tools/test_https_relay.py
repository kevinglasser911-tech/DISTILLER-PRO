#!/usr/bin/env python3
from pathlib import Path
import importlib.util, json, subprocess, tempfile, threading, urllib.request, urllib.error
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('relay',root/'tools/https_relay/relay.py'); relay=importlib.util.module_from_spec(spec);spec.loader.exec_module(relay)
key='123456789012345678901234'; calls=[]; code=[200]
def fake(token,chat,text):
 calls.append((token,chat,text));return code[0]
relay.send_telegram=fake
with relay.make_server(('127.0.0.1',0),'123456:fake','-1234567',key) as server:
 t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
 def post(k=key,body={'text':'Тест'},path='/send'):
  req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+path,data=json.dumps(body).encode(),headers={'X-Relay-Key':k,'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req) as r:return r.status,json.load(r)
  except urllib.error.HTTPError as e:return e.code,json.load(e)
 assert post('wrong')[0]==407 and not calls
 assert post(body={'text':''})[0]==400 and not calls
 assert post(path='/other')[0]==404 and not calls
 assert post()==(200,{'ok':True}) and calls==[('123456:fake','-1234567','Тест')]
 assert post()[0]==503
 for status in (400,401,403,429,502):
  server.last_attempt=-10;code[0]=status;assert post()==(status,{'ok':False})
 server.shutdown();t.join()
s=(root/'telegram_notify.h').read_text();host=s[s.index('static bool tgHostValid'):s.index('static uint8_t tgPreferred122')];struct=s[s.index('struct TgSettings'):s.index('static TgSettings tg;')];source='''#include <cstring>\n#include <cstdint>\n#include <cstddef>\n#include <cassert>\n'''+struct+host+'''\nint main(){assert(offsetof(TgSettings,token)==6);assert(offsetof(TgSettings,chat)==102);assert(offsetof(TgSettings,key)==126);assert(offsetof(TgSettings,relayHost)==191);assert(512+sizeof(TgSettings)<=1020);assert(tgHostValid("relay.example.com"));assert(!tgHostValid("https://example.com"));assert(!tgHostValid("x.com/path"));assert(!tgHostValid("1.2.3.4"));assert(!tgHostValid("x..com"));assert(!tgHostValid("-a.com"));assert(!tgHostValid("a-.com"));}\n'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'test.cpp';f.write_text(source);subprocess.run(['g++','-std=c++11',str(f),'-o',str(Path(d)/'test')],check=True);subprocess.run([str(Path(d)/'test')],check=True)
print('PASS: relay auth, validation, routing, rate limit, upstream status; EEPROM offsets and hostname checks')
