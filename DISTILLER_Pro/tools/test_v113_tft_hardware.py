#!/usr/bin/env python3
"""Native test of the actual profile/geometry helpers (not an ESP32 build)."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
code=r'''
#include <cassert>
#include <cstdio>
#include "tft_hardware113.h"
int main(){
 auto d=tftHardwareUnpack113(0);assert(d.model==0&&d.rotation==1&&d.invert==1);
 for(unsigned m=0;m<2;m++)for(unsigned t=0;t<3;t++)for(unsigned r=1;r<=3;r+=2)for(unsigned i=0;i<2;i++){
  TftHardware113 p;p.model=m;p.tab=t;p.rotation=r;p.invert=i;assert(tftHardwareValid113(p));auto q=tftHardwareUnpack113(tftHardwarePack113(p));assert(q.model==m&&q.tab==t&&q.rotation==r&&q.invert==i);
 }
 TftHardware113 p;p.rotation=0;assert(!tftHardwareValid113(p));assert(tftHardwareUnpack113(tftHardwarePack113(p)).rotation==1);p.rotation=1;p.model=2;assert(!tftHardwareValid113(p));
 int16_t a,n;assert(tftScaleSpan113(0,320,320,160,a,n)&&a==0&&n==160);assert(tftScaleSpan113(0,240,240,128,a,n)&&a==0&&n==128);
 assert(tftScaleSpan113(319,1,320,160,a,n)&&a==159&&n==1);assert(tftScaleSpan113(-5,10,320,160,a,n)&&a==0&&n==2);assert(!tftScaleSpan113(320,1,320,160,a,n));assert(!tftScaleSpan113(-5,4,320,160,a,n));assert(!tftScaleSpan113(0,0,320,160,a,n));
 for(int x=0;x<320;x++)assert(tftScaleSpan113(x,1,320,160,a,n)&&a>=0&&a+n<=160);for(int y=0;y<240;y++)assert(tftScaleSpan113(y,1,240,128,a,n)&&a>=0&&a+n<=128);
 puts("PASS: 24 TFT hardware profiles, invalid profile fallback, pixel mapping and clipping");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'profile.cpp';p.write_text(code);exe=Path(d)/'profile';subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
s=(root/'DISTILLER_Pro.ino').read_text();assert 'tftSmall113.initR(tabs[tftHardwareActive113.tab])' in s and 'tftWide113.init(240,320)' in s;assert 'tftHardwareLoad113();' in s and 'compactCard113(i,ch)' in s;assert 'p.putUInt("profile",packed)' in s and 'p.getUInt("profile",0)==packed' in s;assert 'if(ui.begin("dp113-tft",false))' in s
print('PASS: driver paths, saved profile verification, reset, compact home hooks (source checks)')
