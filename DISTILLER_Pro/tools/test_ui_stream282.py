#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile,re
root=Path(__file__).resolve().parents[1]
code=r'''
#include "ui_stream282.h"
#include <cassert>
#include <vector>
#include <algorithm>
#include <cstring>
int main(){
 uint8_t h[480],b[107438];for(size_t i=0;i<sizeof(h);++i)h[i]=i%251;for(size_t i=0;i<sizeof(b);++i)b[i]=i%253;
 UiStreamCursor282 t;std::vector<uint8_t> out;t.begin(10);int calls=0;
 for(uint32_t now=10;now<30000;now+=10){int before=calls;int r=t.tick(now,h,sizeof(h),b,sizeof(b),[&](const uint8_t* p,size_t n){++calls;assert(n<=2048);if(calls%3==0)return 0;int k=std::min(n,size_t(1133));out.insert(out.end(),p,p+k);return k;});assert(calls-before<=1);if(r==1)break;assert(r==0);}
 assert(out.size()==sizeof(h)+sizeof(b));assert(!memcmp(out.data(),h,sizeof(h)));assert(!memcmp(out.data()+sizeof(h),b,sizeof(b)));
 t.begin(100);auto blocked=[](const uint8_t*,size_t){return 0;};assert(t.tick(5099,h,sizeof(h),b,sizeof(b),blocked)==0);assert(t.tick(5100,h,sizeof(h),b,sizeof(b),blocked)==-1);
 t.begin(0xfffffff0u);assert(t.tick(0x20,h,sizeof(h),b,sizeof(b),blocked)==0);assert(t.tick(0xfffffff0u+5000u,h,sizeof(h),b,sizeof(b),blocked)==-1);
 t.begin(0);auto one=[](const uint8_t*,size_t){return 1;};for(uint32_t now=0;now<30000;now+=1000)assert(t.tick(now,h,sizeof(h),b,sizeof(b),one)==0);assert(t.tick(30000,h,sizeof(h),b,sizeof(b),one)==-1);
 t.begin(0);assert(t.tick(1,h,sizeof(h),b,sizeof(b),[](const uint8_t*,size_t){return -1;})==-1);
 t.begin(0);assert(t.tick(1,h,sizeof(h),b,sizeof(b),[](const uint8_t*,size_t n){return int(n+1);})==-1);
 t.begin(0);assert(t.tick(1,h,sizeof(h),nullptr,0,[](const uint8_t*,size_t n){return int(n);})==1);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(code);exe=Path(d)/'test';subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
s=(root/'DISTILLER_Pro.ino').read_text(); handler=s.split('webServer.on("/", HTTP_GET, []()')[1].split('});',1)[0];assert 'uiBegin282()' in handler and 'send_P' not in handler
assert 'MSG_DONTWAIT' in s and 'If-None-Match")==DISTILLER_WEB_ETAG' in s
assert 'loopSlowRecent' in (root/'web_source.html').read_text()
print('PASS: full and partial writes, would-block, bounded tick, timeouts, rollover, fatal error, header-only 304; static route wiring')
