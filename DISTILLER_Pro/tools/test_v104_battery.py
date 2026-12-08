#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'DISTILLER_Pro.ino').read_text()
a=s[s.index('uint16_t readBatteryAdcAverage() {'):s.index('uint8_t estimateLiIonPercent')]
b=s[s.index('static void updateBatteryPercent104'):s.index('void batteryTask() {')]
code='''#include <cstdint>
#include <cstdlib>
#include <cassert>
#include <cstdio>
#include "stability117.h"
#define BATTERY_ADC_PIN 0
static uint16_t samples[8];static unsigned pos=0;
static uint16_t analogReadMilliVolts(int){return samples[pos++];}static void delayMicroseconds(int){}
static uint8_t batteryPercent=0,batteryPctVotes=0;static int8_t batteryPctDirection=0;
'''+a+b+'''
int main(){for(unsigned i=0;i<8;i++)samples[i]=1850;samples[0]=0;samples[7]=4000;assert(readBatteryAdcAverage()==1850);pos=0;for(auto& x:samples)x=0;assert(readBatteryAdcAverage()==0);pos=0;for(auto& x:samples)x=2500;assert(readBatteryAdcAverage()==2500);
updateBatteryPercent104(60,true,false);assert(batteryPercent==60);updateBatteryPercent104(62,false,false);assert(batteryPercent==60);updateBatteryPercent104(58,false,false);assert(batteryPercent==60);updateBatteryPercent104(58,false,false);assert(batteryPercent==58);updateBatteryPercent104(67,false,false);assert(batteryPercent==58);updateBatteryPercent104(67,false,false);assert(batteryPercent==58);updateBatteryPercent104(67,false,false);assert(batteryPercent==67);updateBatteryPercent104(40,false,false);assert(batteryPercent==67);updateBatteryPercent104(40,false,false);assert(batteryPercent==40);updateBatteryPercent104(1,false,true);assert(batteryPercent==1);puts("PASS: ADC spikes, sustained rail faults, percentage hysteresis and critical change");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'battery.cpp';p.write_text(code);exe=Path(d)/'battery';subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
