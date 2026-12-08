#!/usr/bin/env python3
"""Exercise the actual checkpoint routine with injected storage failures (native C++)."""
from pathlib import Path
import subprocess,tempfile,re
root=Path(__file__).resolve().parents[1]
s=(root/'reliability.h').read_text(); fn=s[s.index('static bool otaCheckpoint281(){'):s.index('static String backupHex281')]
code=r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>
using std::size_t;
struct String:std::string {using std::string::string; void toCharArray(char* p,size_t n){snprintf(p,n,"%s",c_str());}};
struct TgSettings {int magic;char token[30];};struct HaConfig {int port;char password[30];};
#define TG_ADDR 0
struct FullBackup255 {uint8_t eeprom[80];HaConfig ha;};
struct OtaCheckpoint281 {FullBackup255 data;char appearance[385];uint32_t crc;};
const char* checkpointStage119="";uint32_t checkpointMs119=0;uint32_t millis(){return 100;}
bool settingsStorageReady=true,eepromBatch=false;int fail=0,writes=0,readbacks=0;std::vector<uint8_t> disk;
bool persistEeprom(){return fail!=1;}bool syncWifiMirrorFromEeprom(){return fail!=2;}
void snapshot255(FullBackup255& b){TgSettings t={42,"token-test"};memcpy(b.eeprom,&t,sizeof(t));b.ha={1883,"mqtt-test"};}
String appearanceRead257(){return String("test");}
uint32_t crc255(uint32_t c,const void* p,size_t n){auto d=(const uint8_t*)p;while(n--)c=(c^*d++)*16777619;return c;}
bool validateBackup255(FullBackup255&){return fail!=3;}bool appearanceValid257(const String&){return fail!=4;}
bool tgRecord281(const TgSettings& t){return fail!=5&&t.magic==42;}bool haRecord281(const HaConfig& h){return fail!=6&&h.port==1883;}
bool haWrite281(const HaConfig&){return fail!=7;}bool syncIntegrations281(const FullBackup255&){return fail!=8;}
bool safeWrite281(const char*,const void* p,size_t n){if(fail==9)return false;++writes;disk.assign((const uint8_t*)p,(const uint8_t*)p+n);return true;}
bool checkpointRead281(OtaCheckpoint281& c){++readbacks;if(fail==10||disk.size()!=sizeof(c))return false;memcpy(&c,disk.data(),sizeof(c));auto crc=c.crc;c.crc=0;bool ok=(~crc255(~0U,&c,sizeof(c)))==crc;c.crc=crc;return ok;}
bool checkpointExtraSave117(uint32_t){return fail!=11;}
'''+fn+r'''
int main(){for(int f:{1,3,4,5,6,9,10,11}){fail=f;assert(!otaCheckpoint281());}fail=0;assert(otaCheckpoint281());assert(readbacks==3);assert(!strcmp(checkpointStage119,"verified"));OtaCheckpoint281 c={};assert(checkpointRead281(c));TgSettings t={};memcpy(&t,c.data.eeprom,sizeof(t));assert(!strcmp(t.token,"token-test"));assert(!strcmp(c.data.ha.password,"mqtt-test"));settingsStorageReady=false;assert(!otaCheckpoint281());settingsStorageReady=true;eepromBatch=true;assert(!otaCheckpoint281());}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'check.cpp';f.write_text(code);exe=Path(d)/'check';subprocess.run(['g++','-std=c++11',str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
manual=(root/'ota_update.h').read_text();online=(root/'online_ota.h').read_text()
assert 'otaCheckpoint281()' not in manual and 'otaCheckpoint281()' not in online
assert manual.index('EEPROM.dirty()&&!persistEeprom()')<manual.index('Update.begin(otaExpected')
start=online[online.index('static bool onlineStart('):online.index('static void onlineSetRepo(')]
assert start.index('EEPROM.dirty()&&!persistEeprom()')<start.index('onlinePreparing118=true')
assert 'onlineLaunch118()' not in start
assert 'if(!onlineLaunch118())' in online
assert online.count('xTaskCreate(onlineWorker')==1
assert online.count('onlineLaunch118()')==2
print('PASS: actual checkpoint function with 8 injected failures, integration bytes preserved; legacy checkpoint compatibility and dirty-settings guards before OTA')
