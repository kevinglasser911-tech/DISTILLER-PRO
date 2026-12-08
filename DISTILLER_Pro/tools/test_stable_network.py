#!/usr/bin/env python3
"""Compile the actual OTA retry policy on the host. No real network traffic."""
from pathlib import Path
import tempfile,subprocess,re
root=Path(__file__).resolve().parents[1]
s=(root/'online_ota.h').read_text()
funcs='\n'.join(re.search(r'static (?:bool|uint32_t) '+name+r'\([^\n]*',s).group() for name in ['onlineTransient'])
funcs+='\n'+s[s.index('static uint32_t onlineWaitMs'):s.index('static uint32_t onlineWaitLeft')]
code=r'''#include <cassert>
#include <stdint.h>
static int onlineHttpStatus=0;
static bool onlinePermanentError=false;
'''+funcs+r'''
int main(){for(int status:{-1,0,408,500,502,503,504}){onlineHttpStatus=status;assert(onlineTransient());}
for(int status:{200,301,400,401,403,404,429}){onlineHttpStatus=status;assert(!onlineTransient());}
onlineHttpStatus=0;onlinePermanentError=true;assert(!onlineTransient());
assert(onlineWaitMs(true,200,0,0,59,1800000000)==60000UL);assert(onlineWaitMs(false,403,0,0,-1,1800000000)==3600000UL);assert(onlineWaitMs(false,429,0,0,-1,1800000000)==3600000UL);assert(onlineWaitMs(false,503,0,0,-1,1800000000)==300000UL);}
'''
code='#include <initializer_list>\n'+code
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'retry.cpp';p.write_text(code);exe=Path(d)/'retry';subprocess.run(['g++','-std=c++11',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
# Catalog retries one smaller complete list; downloads retain up to three connection attempts.
assert 'attempt<2&&!onlineCancel.load()' in s and 'attempt<3&&!onlineCancel.load()' in s
assert 'onlineNotify' not in s and 'tgEnqueue' not in s
assert 'c.cert_pem=onlineCa' in s and 'setInsecure' not in s
assert 'esp_ota_abort(handle)' in s and 'esp_ota_set_boot_partition' in s
print('PASS: retry classification, 2 catalog / 3 download attempts, scheduling, TLS/OTA guards and no Telegram OTA notification')
