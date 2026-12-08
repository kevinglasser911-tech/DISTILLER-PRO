#!/usr/bin/env python3
"""Exercise the actual OTA preparation branch with native mocks; no TLS or flash."""
from pathlib import Path
import subprocess,tempfile
r=Path(__file__).resolve().parents[1]
s=(r/'online_ota.h').read_text()
ready=s[s.index('static bool onlineReadyRam118()'):s.index('static bool onlineLaunch118()')]
prep=s[s.index('    if(onlinePreparing118){',s.index('static void onlineTick()')):s.index('    if(!onlineDone.load())return;',s.index('static void onlineTick()'))]
code=r'''
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <atomic>
uint32_t now=0,millisHeap=90000,block=40000;uint32_t millis(){return now;}
struct {bool limited=false;} ram117;
struct {uint32_t getFreeHeap(){return millisHeap;} uint32_t getMaxAllocHeap(){return block;}} ESP;
struct {int current=0;int owner(){return current;}} network117;
constexpr int NET_NONE117=0;
bool onlinePreparing118=true,onlineOtaBusy=true,onlineOtaWriting=true,tgBusy=false;void* haWorkerHandle=nullptr;void* tgJobs=nullptr;void* tgResults=nullptr;
uint32_t onlinePrepareAt118=0,onlineNext=0;const char* onlineState="checking";char onlineMessage[192]={};std::atomic<bool> onlineCancel{false},haPause116{true};std::atomic<int> onlinePhase{3};int launches=0;bool launchOk=true;
void onlineText(char* p,size_t n,const char* s){snprintf(p,n,"%s",s);}
bool onlineLaunch118(){++launches;onlinePreparing118=false;if(!launchOk){onlineOtaBusy=false;onlineOtaWriting=false;haPause116.store(false);}return launchOk;}
'''+ready+'\nvoid prepareTick(){\n'+prep+'\n}\n'+r'''
void reset(){now=0;millisHeap=90000;block=40000;ram117.limited=false;network117.current=0;onlinePreparing118=onlineOtaBusy=onlineOtaWriting=true;onlineCancel.store(false);haPause116.store(true);onlinePhase.store(3);launches=0;launchOk=true;tgBusy=false;haWorkerHandle=tgJobs=tgResults=nullptr;}
int main(){reset();tgBusy=true;haWorkerHandle=(void*)1;tgJobs=tgResults=(void*)1;network117.current=2;prepareTick();assert(launches==0);tgBusy=false;haWorkerHandle=nullptr;network117.current=0;prepareTick();assert(launches==0);tgJobs=tgResults=nullptr;millisHeap=79000;prepareTick();assert(launches==0);millisHeap=90000;block=31000;prepareTick();assert(launches==0);block=40000;ram117.limited=true;prepareTick();assert(launches==0);ram117.limited=false;prepareTick();assert(launches==1&&!onlinePreparing118&&onlineOtaBusy&&haPause116.load());
reset();onlineCancel.store(true);prepareTick();assert(launches==0&&!onlineOtaBusy&&!onlineOtaWriting&&!haPause116.load());
reset();millisHeap=10000;now=60000;prepareTick();assert(!onlineOtaBusy&&!onlinePreparing118&&!haPause116.load());
reset();launchOk=false;prepareTick();assert(launches==1&&!onlineOtaBusy&&!haPause116.load()&&onlineNext==60000);
puts("PASS: OTA drains TG/MQTT, frees queues, waits for lease and RAM/block, resumes after cancel, timeout or launch error");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(code);exe=p.with_suffix('');subprocess.run(['g++','-std=c++11',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'if(haWorkerHandle)haStop117.store(true)' in s
assert 'if(!onlineDone.load())return;\n    onlineOtaBusy=false;onlineOtaWriting=false;haPause116.store(false);' in s
assert 'if(!onlineOtaBusy||(!onlinePreparing118&&onlineInstall))' in s
