#!/usr/bin/env python3
"""Native test of OTA app header, split version marker and downgrade comparison."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
code=r'''#include "ota_guard.h"
#include <cassert>
int main(){uint8_t b[36]={};b[0]=0xe9;b[1]=1;b[12]=5;b[32]=0x32;b[33]=0x54;b[34]=0xcd;b[35]=0xab;assert(otaAppHeader(b,sizeof(b)));assert(!otaAppHeader(b,35));b[12]=0;assert(!otaAppHeader(b,sizeof(b)));b[12]=5;b[32]=0;assert(!otaAppHeader(b,sizeof(b)));assert(otaCompareVersion("V27.1-C3","V27.2-C3")==-1);assert(otaCompareVersion("V27.10-C3","V27.2-C3")==1);assert(otaCompareVersion("V27.2.1-C3","V27.2-C3")==1);assert(otaCompareVersion("V27.2-C3","V27.2-C3")==0);assert(otaCompareVersion("V27.2-other","V27.2-C3")==-2);assert(otaCompareVersion("","V27.2-C3")==-2);OtaMarkerScan s;const char a[]="DISTILLER_FW_VERSION:V27.1-C3";for(size_t i=0;i<sizeof(a);i++)s.feed((const uint8_t*)a+i,1);assert(strcmp(s.result(),"V27.1-C3")==0);s.feed((const uint8_t*)a,sizeof(a));assert(strcmp(s.result(),"V27.1-C3")==0);const char c[]="DISTILLER_FW_VERSION:V27.3-C3";s.feed((const uint8_t*)c,sizeof(c));assert(!*s.result());}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'test.cpp';f.write_text(code);exe=Path(d)/'test';subprocess.run(['g++','-std=c++11','-I',str(root),str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('PASS: C3 app header, version scanner split across chunks, conflicting markers, downgrade and same/new version')
