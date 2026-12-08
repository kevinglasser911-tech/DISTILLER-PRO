#!/usr/bin/env python3
"""Compile actual GitHub release parser against system libcjson."""
from pathlib import Path
import subprocess,tempfile,json,copy
root=Path(__file__).resolve().parents[1]
s=(root/'online_ota.h').read_text()
prefix=s[s.index('static constexpr unsigned onlineListLimit'):s.index('struct OnlineResult')]
parser=s[s.index('static void onlineText'):s.index('struct OnlineHeaders')]
sha='98b587324af2a62e90e184de1f6b53261009eb84b21f67e75c0a8855a44671ee'
base={'tag_name':'v29.0','draft':False,'prerelease':False,'body':'Premium UI','assets':[{'name':'DISTILLER_Pro.ino.bin','state':'uploaded','size':1650000,'browser_download_url':'https://github.com/kevinglasser911-tech/DISTILLER-PRO/releases/download/v29.0/DISTILLER_Pro.ino.bin','digest':'sha256:'+sha}]}
def version(tag):
 b=copy.deepcopy(base);b['tag_name']=tag;b['assets'][0]['browser_download_url']=b['assets'][0]['browser_download_url'].replace('v29.0',tag);return b
def asset(**kwargs):
 b=copy.deepcopy(base);b['assets'][0].update(kwargs);return b
cases=[(base,True,-1),(version('v30.2'),True,0),(version('v30.3'),True,1),(version('v30.10'),True,1),(version('v30.2.1'),True,1),(version('v30..2'),False,0),(version('v030.2'),False,0),(version('v30.3-beta'),False,0),({**base,'draft':True},False,0),({**base,'prerelease':True},False,0),({**base,'tag_name':'v30.3'},False,0),({**base,'assets':[]},False,0),({**base,'assets':base['assets']*2},False,0),(asset(digest=None),True,-1),(asset(digest='sha256:abc'),False,0),(asset(size=32767),False,0),(asset(size=50000.5),False,0),(asset(state='new'),False,0),(asset(name='bootloader.bin'),False,0),(asset(browser_download_url='https://github.com/other/releases/download/v29.0/DISTILLER_Pro.ino.bin'),False,0),({**base,'body':None},True,-1),({**base,'assets':[{'name':'README.md'},*base['assets']]},True,-1)]
header='''#include <cassert>
#include <cstdio>
#include <cstring>
#include <cctype>
#include <memory>
#include <utility>
#include "ota_guard.h"
#include "stability116.h"
extern "C" {
struct cJSON {cJSON* next; cJSON* prev; cJSON* child; int type; char* valuestring; int valueint; double valuedouble; char* string;};
cJSON* cJSON_ParseWithOpts(const char*,const char**,int);cJSON* cJSON_GetObjectItemCaseSensitive(const cJSON*,const char*);int cJSON_IsString(const cJSON*);int cJSON_IsFalse(const cJSON*);int cJSON_IsTrue(const cJSON*);int cJSON_IsArray(const cJSON*);int cJSON_IsNumber(const cJSON*);int cJSON_IsNull(const cJSON*);int cJSON_IsObject(const cJSON*);void cJSON_Delete(cJSON*);
}
'''
cases += [(version('v1.0'),True,1),(version('v1.1'),True,1),(version('v1.0.1'),True,1)]
source=header+prefix+parser+'\nint main(){\n'
cases += [(version('V1.0.3'),True,1),(version('V1.0.3-C3'),True,1),(version('v1.0.3-c3'),True,1),(asset(digest=''),True,-1)]
cases += [(version('V1.1.3-RC'),False,0),(version('V1.1.3-C3-RC'),False,0),(version('V1.1.3-RC-C3'),False,0),(version('V1.1.3-RC-RC'),False,0),(version('V1.1.3-beta'),False,0)]
for obj,ok,order in cases:
 data=json.dumps(obj,ensure_ascii=True)
 expected_sha=sha if any(a.get("name")=="DISTILLER_Pro.ino.bin" and a.get("digest") for a in obj.get("assets",[])) else ""
 source+='{ OnlineRelease r={}; assert(onlineParse(R"JSON('+data+')JSON",r)=='+str(ok).lower()+');'+(f'assert(r.available && r.size==1650000 && strcmp(r.sha,"{expected_sha}")==0 && otaCompareVersion(r.version,"V30.2-C3")=={order});' if ok else '')+'}\n'
rc=version('V1.1.3-RC');rc['prerelease']=True
legacy_rc=version('V1.1.5');legacy_rc['assets'].append({'name':'DISTILLER_PRO_V1_1_5_RC.1.zip'})
for obj in (rc,legacy_rc,{**version('V1.1.9'),'prerelease':True}):
 source+='{ OnlineRelease r={}; assert(!onlineParse(R"JSON('+json.dumps(obj)+')JSON",r));assert(!r.available); }\n'
page=json.dumps([version('V1.0.3-C3')])
source+='{ OnlineRelease r={}; bool empty=false,parsed=false; assert(onlineParse(R"JSON('+page+')JSON",r,nullptr,&empty,&parsed)&&parsed&&!empty); assert(strcmp(r.tag,"V1.0.3-C3")==0); assert(!onlineParse("[]",r,nullptr,&empty,&parsed)&&empty&&parsed); assert(!onlineParse("[{},{}]",r,nullptr,&empty,&parsed)&&!parsed); assert(!onlineParse("{}",r,nullptr,&empty,&parsed)&&!parsed); }\n'
source+='assert(otaCompareVersion("V30.3-C3","V30.2-C3")==1);assert(otaCompareVersion("V1.0-C3","V30.3-C3")==1);assert(otaCompareVersion("V30.3-C3","V1.0-C3")==-1);assert(otaCompareVersion("V1.1-C3","V1.0-C3")==1);assert(otaCompareVersion("V1.0-C3","V1.0-C3")==0);assert(otaCompareVersion("V1.0.1-C3","V1.0-C3")==1);assert(otaCompareVersion("V1.10-C3","V1.2-C3")==1);\n'
long=version('v1.0.4');long['body']='Новая версия: '+'Полный список изменений. '*65
raw=json.dumps(long,ensure_ascii=True)
source+='{ OnlineRelease r={}; assert(onlineParse(R"JSON('+raw+')JSON",r)); assert(r.notes && strlen(r.notes.get())>384 && strlen(r.notes.get())<=onlineNoteLimit && r.notesTruncated); assert(onlineParse(R"JSON('+raw+')JSON",r,nullptr,nullptr,nullptr,400)); assert(r.notesTruncated && strlen(r.notes.get())<=400); }\n'
custom=version('v1.1.1');custom['assets'][0]['browser_download_url']='https://github.com/Example/MyRepo/releases/download/v1.1.1/DISTILLER_Pro.ino.bin'
source+='strcpy(onlineAssetPrefix,"https://github.com/example/myrepo/releases/download/");{ OnlineRelease r={}; assert(onlineParse(R"JSON('+json.dumps(custom)+')JSON",r));assert(!onlineParse(R"JSON('+json.dumps(base)+')JSON",r)); }\n'
source+=f'puts("PASS: {len(cases)} actual C++ GitHub release parser cases");}}\n'
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(source);exe=Path(d)/'test'
 subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-Wl,-l:libcjson.so.1','-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
manual=(root/'ota_update.h').read_text()
assert '!otaCheckpoint281()' not in manual and 'EEPROM.dirty()&&!persistEeprom()' in manual
assert '!otaCheckpoint281()' not in s and 'EEPROM.dirty()&&!persistEeprom()' in s
print('PASS: OTA no longer requires a checkpoint; dirty settings are committed')
