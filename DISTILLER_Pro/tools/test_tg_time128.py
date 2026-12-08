#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'DISTILLER_Pro.ino').read_text();f=s[s.index('static bool tgLocalStamp128('):s.index('static void tgPanelText114(uint8_t command,char* out,size_t cap){')]
code=r'''#include <ctime>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <cassert>
int q=12;int tgZoneQuarter(){return q;}
'''+f+r'''
int main(){char s[48];assert(tgLocalStamp128(1796725492,"%H:%M:%S",s,sizeof(s)));assert(!strcmp(s,"13:24:52 UTC+03:00"));assert(tgLocalStamp128(1796766600,"%d.%m %H:%M",s,sizeof(s)));assert(!strcmp(s,"09.12 00:50 UTC+03:00"));q=-14;assert(tgLocalStamp128(1796725492,"%H:%M:%S",s,sizeof(s)));assert(!strcmp(s,"06:54:52 UTC-03:30"));assert(!tgLocalStamp128(0,"%H:%M",s,sizeof(s)));puts("PASS: local timestamps, timezone offset, midnight and unsynchronized clock");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(code);subprocess.run(['g++','-std=c++11',str(p),'-o',str(Path(d)/'t')],check=True);subprocess.run([str(Path(d)/'t')],check=True)
