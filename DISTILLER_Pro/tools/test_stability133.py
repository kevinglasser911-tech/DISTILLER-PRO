#!/usr/bin/env python3
"""Native regression tests of the stability candidate (no physical hardware)."""
from pathlib import Path
import subprocess, tempfile
root=Path(__file__).resolve().parents[1]
ino=(root/'DISTILLER_Pro.ino').read_text()
tg=(root/'telegram_notify.h').read_text()
rel=(root/'reliability.h').read_text()
arc=(root/'smart256.h').read_text()
ota=(root/'ota_update.h').read_text()
timer=ino[ino.index('uint64_t processElapsed = 0;'):ino.index('// ---------- WEB TELEMETRY:')]
observe=tg[tg.index('static void tgObserve('):tg.index('static bool tgValid(')]
tick=rel[rel.index('static void historyTick(){'):rel.index('static bool maintenanceAllowed()')]
source=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include "stability117.h"
static int64_t micros64=0;
static int64_t esp_timer_get_time(){return micros64;}
'''+timer+r'''
static struct {uint8_t mode=1,mask=127;} tg;
static unsigned attempts=0,accepted=0;
static uint8_t lastKind=255;
static bool full=false;
static const char* channelName(uint8_t){return "sensor";}
static float channelTemperature(uint8_t){return 21.5f;}
static uint32_t tgEnqueue(uint8_t kind,uint8_t,const char*){
 ++attempts;lastKind=kind;if(full)return 0;++accepted;return accepted;
}
'''+observe+r'''
static uint32_t nowMs=0,historyLastAttempt=0;
static bool historyMounted=true,onlineOtaBusy=false,otaStarted=false,wifiTrial=false,webWifiScanStarted=false,historyWriteFailed=false,saveOK=false;
static uint32_t otaRebootAt=0,historyCount=1,historyCalls=0,events=0;
static uint32_t millis(){return nowMs;}
static struct {uint32_t getFreeHeap(){return 100000;}} ESP;
static bool historySave(){++historyCalls;historyWriteFailed=!saveOK;return saveOK;}
static void addWebEvent(const char*,int){++events;}
'''+tick+r'''
int main(){
 RamPolicy117 ram;
 ram.tick(0xfffffff0u,44000,50000);assert(ram.limited&&ram.entries==1);
 ram.tick(0,61000,25000);assert(ram.limited&&ram.recovering);
 ram.tick(1,61000,25000);assert(ram.limited);
 ram.tick(14999,61000,25000);assert(ram.limited);
 ram.tick(15000,61000,25000);assert(!ram.limited);
 ram.tick(15001,100000,15000);assert(ram.limited&&ram.entries==2);
 ram.tick(16000,61000,25000);ram.tick(20000,59000,25000);
 ram.tick(21000,61000,25000);ram.tick(35999,61000,25000);assert(ram.limited);
 ram.tick(36000,61000,25000);assert(!ram.limited);

 HeapTrend133 trend;
 for(uint32_t n=0;n<5;++n)trend.tick(n*60000,100000,true);
 assert(trend.baseline==100000&&trend.warmup==5);
 trend.tick(300000,1000,false);assert(!trend.lowSamples);
 for(uint32_t n=5;n<14;++n)trend.tick(n*60000,87000,true);
 assert(!trend.warning&&trend.lowSamples==9);
 trend.tick(14*60000,87000,true);assert(trend.warning);
 trend.tick(15*60000,99000,true);assert(!trend.warning&&!trend.lowSamples);

 micros64=4294967000000LL;processStarted=processClock133();processTimerRunning=true;
 micros64+=4500000LL;assert(processSeconds133()==4);
 micros64+=8640000000000LL;assert(processSeconds133()==8640004);
 processElapsed=processClock133()-processStarted;processTimerRunning=false;
 assert(processSeconds133()==8640004);

 int8_t st[3]={1,-1,-1};
 tgObserve(st,st,100);tgObserve(st,st,3100);assert(!attempts);
 st[0]=2;tgObserve(st,st,3200);full=true;
 tgObserve(st,st,6200);assert(attempts==1&&!accepted);
 tgObserve(st,st,11199);assert(attempts==1);
 full=false;tgObserve(st,st,11200);assert(attempts==2&&accepted==1&&lastKind==0);
 tgObserve(st,st,30000);assert(attempts==2);
 tg.mask=0;st[0]=3;tgObserve(st,st,30100);tgObserve(st,st,33100);assert(attempts==2);
 st[0]=-1;tgObserve(st,st,34000);tg.mask=127;
 st[0]=3;tgObserve(st,st,35000);tgObserve(st,st,38000);assert(accepted==2&&lastKind==1);

 nowMs=899999;historyTick();assert(!historyCalls);
 nowMs=900000;historyTick();assert(historyCalls==1&&events==1&&historyWriteFailed);
 nowMs=1199999;historyTick();assert(historyCalls==1);
 nowMs=1200000;historyTick();assert(historyCalls==2&&events==1);
 nowMs=1500000;saveOK=true;historyTick();assert(historyCalls==3&&events==2&&!historyWriteFailed);
 nowMs=2399999;historyTick();assert(historyCalls==3);
 nowMs=2400000;historyTick();assert(historyCalls==4&&events==2);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'stability.cpp';p.write_text(source)
 exe=p.with_suffix('')
 subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
# Source-level guards complement the native tests; physical flash and RF need hardware.
assert 'check.seq==h.seq&&check.crc==h.crc' in rel
assert 'verify.seq==h.seq&&verify.crc==h.crc' in arc
for code in (rel,arc):
 assert 'slot^=1;h=slot?b:a;restored=0;' in code
assert 'network117.owner()!=NET_LOCAL117' in ota
assert 'else if(otaVerified131&&!otaPowerFresh())' in ota
assert 'lowSent=tgEnqueue(4,255,msg)!=0;' in ino
assert 'a.processSeconds=processSeconds133();' in (root/'ha_mqtt.h').read_text()
print('PASS: RAM hysteresis and rollover, quiescent heap trend, process timer, Telegram queue retry, history checkpoint retry and OTA guards')
