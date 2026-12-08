#!/usr/bin/env python3
"""Exercise the actual network gate, RAM hysteresis, and paired checkpoint validator."""
from pathlib import Path
import subprocess,tempfile,re
root=Path(__file__).resolve().parents[1]
r=(root/'reliability.h').read_text(); ino=(root/'DISTILLER_Pro.ino').read_text(); tg=(root/'telegram_notify.h').read_text(); ha=(root/'ha_mqtt.h').read_text(); ota=(root/'ota_update.h').read_text(); online=(root/'online_ota.h').read_text()
parts=[re.search(r'struct BackupExtra116 \{[^\n]+',r).group(),re.search(r'static uint32_t crc255\([^\n]+',r).group(),re.search(r'static bool backupExtraValid116\([^\n]+',r).group(),re.search(r'struct CheckpointExtra117 \{[^\n]+',r).group()]
code='''#include <cassert>
#include <cstring>
#include <thread>
#include <vector>
#include "stability117.h"
#include "online_repo111.h"
#include "tft_hardware113.h"
'''+ '\n'.join(parts)+'''
static CheckpointExtra117 disk;
static bool readable=true;
static bool safeRead281(const char* key,void* out,size_t n){if(!readable||strcmp(key,"preota-extra")||n!=sizeof(disk))return false;memcpy(out,&disk,n);return true;}
'''+re.search(r'static bool checkpointExtraRead117\([^\n]+',r).group()+'''
int main(){
 NetGate117 g;assert(!g.acquire(NET_NONE117));assert(g.acquire(NET_TG117));assert(!g.acquire(NET_HA117));g.release(NET_OTA117);assert(g.owner()==NET_TG117);g.release(NET_TG117);assert(!g.owner());
 {NetLease117 l(g,NET_HA117);assert(l.held);NetLease117 m(g,NET_OTA117);assert(!m.held);}assert(!g.owner());
 std::atomic<int> in{0};std::atomic<int> count{0};std::vector<std::thread> v;for(int i=1;i<=4;i++)v.emplace_back([&,i](){for(int j=0;j<1000;j++){while(!g.acquire((NetOwner117)i))std::this_thread::yield();assert(in.fetch_add(1)==0);++count;assert(in.fetch_sub(1)==1);g.release((NetOwner117)i);}});for(auto& t:v)t.join();assert(count==4000&&!g.owner());
 RamPolicy117 p;p.tick(1,44999,40000);assert(p.limited&&p.entries==1);p.tick(1000,60000,24000);p.tick(15999,60000,24000);assert(p.limited);p.tick(16000,60000,24000);assert(!p.limited);p.tick(16001,100000,15999);assert(p.limited&&p.entries==2);p.tick(17000,60000,24000);p.tick(20000,59000,24000);p.tick(32000,60000,24000);p.tick(46999,60000,24000);assert(p.limited);p.tick(47000,60000,24000);assert(!p.limited);
 RamPolicy117 wrap;wrap.tick(0xfffff000,100,100);wrap.tick(0xfffff001,60000,24000);wrap.tick(0xfffff001+15000U,60000,24000);assert(!wrap.limited);
 assert(batteryVotes117(9,false)==3&&batteryVotes117(-9,false)==2&&batteryVotes117(-99,true)==1);
 disk={};disk.baseCrc=123;disk.extra.magic=0x44503136UL;disk.extra.profile=tftHardwarePack113(TftHardware113{});strcpy(disk.extra.repo,"test/project");disk.extra.autoCheck=1;disk.extra.includeRC=0;disk.extra.crc=~crc255(~0U,&disk.extra,sizeof(disk.extra));disk.crc=~crc255(~0U,&disk,sizeof(disk));CheckpointExtra117 e={};assert(checkpointExtraRead117(123,e));assert(!checkpointExtraRead117(124,e));readable=false;assert(!checkpointExtraRead117(123,e));readable=true;disk.extra.repo[0]='X';assert(!checkpointExtraRead117(123,e));disk.crc=0;disk.crc=~crc255(~0U,&disk,sizeof(disk));assert(!checkpointExtraRead117(123,e));
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'native.cpp';p.write_text(code);exe=p.with_suffix('');subprocess.run(['g++','-std=c++14','-pthread','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'network117.acquire(NET_TG117)' in tg and 'network117.release(NET_TG117)' in tg and 'tgDone117.store(true)' in tg
assert 'haStopped117.store(true);vTaskDelete(nullptr)' in ha and 'NetLease117 lease(network117,NET_HA117)' in ha
assert 'network117.acquire(NET_OTA117)' in online and 'network117.release(NET_OTA117)' in online
assert 'network117.acquire(NET_LOCAL117)' in ota and 'network117.release(NET_LOCAL117)' in ota
assert 'checkpointExtraSave117(expected)' in r and 'checkpointExtraRead117(c->crc,e)' in r
assert 'sameOrigin117()&&webServer.header' in ino and 'sameOrigin117()&&webServer.header' in ota
assert 'deferredDrawn117' in ino and 'recordBoot117(resetCode117,previousStage)' in ino
print('PASS: 4000 contended network leases, RAM hysteresis and wrap, battery policy, checkpoint CRC/binding and source wiring')
