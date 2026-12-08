#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
code=r'''#include "tft_night.h"
#include <cassert>
int main(){static_assert(sizeof(TftNightPrefs)==8,"layout");TftNightPrefs n={TFT_NIGHT_MAGIC,1,22,7,12};time_t d=1700006400;assert(d%86400==0);assert(isTftNight(d,n));assert(!isTftNight(d+12*3600,n));assert(isTftNight(d+20*3600,n));assert(!isTftNight(0,n));n.startHour=8;n.endHour=10;n.utcQuarter=0;assert(isTftNight(d+9*3600,n));assert(!isTftNight(d+10*3600,n));n.startHour=n.endHour;assert(!validTftNight(n));n.startHour=8;n.enabled=0;assert(!isTftNight(d+9*3600,n));}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'test.cpp';f.write_text(code);exe=Path(d)/'test';subprocess.run(['g++','-std=c++11','-I',str(root),str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('PASS: TFT night schedule UTC offset, overnight/daytime boundaries, no NTP, disabled and invalid config')
