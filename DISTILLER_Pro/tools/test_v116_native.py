#!/usr/bin/env python3
"""Native tests for new V1.1.6 policy + actual backup extension validation."""
from pathlib import Path
import subprocess,tempfile,re
root=Path(__file__).resolve().parents[1]
r=(root/'reliability.h').read_text(); ino=(root/'DISTILLER_Pro.ino').read_text(); ota=(root/'ota_update.h').read_text(); online=(root/'online_ota.h').read_text()
parts=[re.search(r'struct BackupExtra116 \{[^\n]+',r).group(),re.search(r'static uint32_t crc255\([^\n]+',r).group(),re.search(r'static bool backupExtraValid116\([^\n]+',r).group()]
code='''#include <cassert>
#include <stdint.h>
#include "stability116.h"
#include "online_repo111.h"
#include "tft_hardware113.h"
'''+ '\n'.join(parts)+'''
static void seal(BackupExtra116 &b){b.crc=0;b.crc=~crc255(~0U,&b,sizeof(b));}
int main(){
 assert(rcArchive116("DISTILLER_PRO_V1_1_5_RC.zip"));assert(rcArchive116("DISTILLER_PRO_V1_1_5_RC.1.zip"));assert(rcArchive116("test_rc-2.ZIP"));assert(!rcArchive116("source.zip"));assert(!rcArchive116("test_RCA.zip"));assert(!rcArchive116("test_RC.bin"));
 assert(filterBattery116(2000,1990)<2000&&filterBattery116(2000,1990)>1990);assert(filterBattery116(2000,1900)<1970);assert(filterBattery116(2000,2100)>2000);
 std::atomic<bool> active{false};{HaActivity116 a(active);assert(active.load());a.release();assert(!active.load());}{HaActivity116 a(active);assert(active.load());}assert(!active.load());
 BackupExtra116 b={};b.magic=0x44503136UL;b.profile=tftHardwarePack113(TftHardware113{});strcpy(b.repo,"example/project");b.autoCheck=1;b.includeRC=0;seal(b);assert(backupExtraValid116(b));b.repo[0]='X';assert(!backupExtraValid116(b));seal(b);assert(backupExtraValid116(b));b.profile^=0x80;seal(b);assert(!backupExtraValid116(b));b.profile=tftHardwarePack113(TftHardware113{});b.includeRC=2;seal(b);assert(!backupExtraValid116(b));b.includeRC=1;strcpy(b.repo,"https://github.com/x/y");seal(b);assert(!backupExtraValid116(b));
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(code);exe=p.with_suffix('');subprocess.run(['g++','-std=c++14','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert ino.index('static bool otaStarted=')<ino.index('String buildStatusJson()') and 'static bool otaStarted=' not in ota
assert 'haPause116.store(true)' in online and 'haPause116.store(false)' in online and 'while(haActive116.load()' in online
assert 'if(ok&&restoreExtra)ok=backupExtraWrite116(extra)' in r and 'backupExtraWrite116(oldExtra)' in r
assert 'restoreExtra=all&&hasExtra' in r
print('PASS: RC assets, battery filter, MQTT activity lifetime, backup CRC/profile/repo/flags, source integration and OTA declaration order')
