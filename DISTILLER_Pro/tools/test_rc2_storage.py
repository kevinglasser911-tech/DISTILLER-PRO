#!/usr/bin/env python3
"""Compile actual RC2 NVS typed writes against a fault-injected host mock."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'DISTILLER_Pro.ino').read_text()
helpers=s[s.index('static esp_err_t storageString118('):s.index('static bool finishEepromBatch()')]
code=r'''
#include <cassert>
#include <cstring>
#include <cstdint>
#include <string>
using esp_err_t=int;using nvs_handle_t=int;
constexpr int ESP_OK=0,ESP_FAIL=-1,ESP_ERR_NVS_NOT_FOUND=1,ESP_ERR_NVS_INVALID_LENGTH=2,NO_SPACE=3,TYPE_MISMATCH=4;
std::string stored;uint8_t theme=0;bool present=false,themePresent=false;int writes=0,commits=0,fail=0;bool corrupt=false;
int nvs_get_str(int,const char*,char* out,size_t* n){if(fail==1)return TYPE_MISMATCH;if(!present)return ESP_ERR_NVS_NOT_FOUND;if(*n<stored.size()+1)return ESP_ERR_NVS_INVALID_LENGTH;strcpy(out,stored.c_str());return ESP_OK;}
int nvs_set_str(int,const char*,const char* v){++writes;if(fail==2)return NO_SPACE;stored=corrupt?"bad":v;present=true;return ESP_OK;}
int nvs_get_u8(int,const char*,uint8_t* v){if(fail==1)return TYPE_MISMATCH;if(!themePresent)return ESP_ERR_NVS_NOT_FOUND;*v=theme;return ESP_OK;}
int nvs_set_u8(int,const char*,uint8_t v){++writes;if(fail==2)return NO_SPACE;theme=corrupt?0:v;themePresent=true;return ESP_OK;}
int nvs_commit(int){++commits;return fail==3?ESP_FAIL:ESP_OK;}
'''+helpers+r'''
int main(){assert(storageString118(0,"title","test")==ESP_OK&&writes==1&&commits==1);assert(storageString118(0,"title","test")==ESP_OK&&writes==1&&commits==1);assert(storageString118(0,"title","")==ESP_OK&&stored.empty());fail=1;assert(storageString118(0,"title","new")==TYPE_MISMATCH);fail=2;assert(storageString118(0,"title","new")==NO_SPACE&&stored.empty());fail=3;assert(storageString118(0,"title","new")==ESP_FAIL);fail=0;corrupt=true;assert(storageString118(0,"title","other")==ESP_FAIL);corrupt=false;assert(storageTheme118(0,7)==ESP_OK&&theme==7);int n=writes;assert(storageTheme118(0,7)==ESP_OK&&writes==n);fail=1;assert(storageTheme118(0,6)==TYPE_MISMATCH);fail=2;assert(storageTheme118(0,6)==NO_SPACE&&theme==7);fail=3;assert(storageTheme118(0,6)==ESP_FAIL);fail=0;corrupt=true;assert(storageTheme118(0,5)==ESP_FAIL);}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'nvs.cpp'; f.write_text(code); exe=f.with_suffix('');subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-fsanitize=undefined',str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'nvs_get_stats("nvs"' in s and 'nvs_flash_erase' not in s
assert 'if(memcmp(&old,&next,sizeof(next))!=0)EEPROM.put(WIFI_STORE_ADDR,next)' in s
assert 'rollback=%s' in s and 'storageReply118();return;' in s
print('PASS: unchanged values, empty strings, NVS no-space/type/commit/readback failures, Wi-Fi rollback reporting; host simulation')
# Actual Wi-Fi save path, with an independent RAM buffer and persisted image.
a=s.index('static bool validWifiStore(const WifiStore& ws) {');valid=s[a:s.index('static bool syncWifiMirror(',a)]
wifi=s[s.index('static bool saveWifiCredentials('):s.index('void loadApPrefs()',s.index('static bool saveWifiCredentials('))]
code=r'''
#include <cassert>
#include <cstring>
#include <cstdio>
#include <cstdint>
#include <string>
#include "StorageTypes.h"
constexpr uint32_t WIFI_STORE_MAGIC=0x57494632UL;constexpr int WIFI_STORE_ADDR=128;
struct String{std::string value;String(const char* x):value(x){}void toCharArray(char* o,size_t n)const{snprintf(o,n,"%s",value.c_str());}};
WifiStore persisted{};int putCount=0,commits=0,failCommit=0,settingsWriteFailures=0;bool mirrorOk=true;
struct MockEeprom{WifiStore buf{};void get(int,WifiStore& x){x=buf;}void put(int,const WifiStore& x){++putCount;buf=x;}} EEPROM;
char storageLastError118[160]="",wifiStorageError118[192]="";
struct SerialMock{void println(const char*){}} Serial;
bool persistEeprom(){++commits;if(failCommit){--failCommit;strcpy(storageLastError118,"EEPROM.commit: ESP_FAIL");return false;}persisted=EEPROM.buf;return true;}
bool syncWifiMirror(const WifiStore&){return mirrorOk;}
'''+valid+wifi+r'''
int main(){assert(saveWifiCredentials("test","12345678"));assert(!strcmp(persisted.ssid,"test"));assert(putCount==1);assert(saveWifiCredentials("test","12345678"));assert(putCount==1);failCommit=1;assert(!saveWifiCredentials("new","12345678"));assert(!strcmp(persisted.ssid,"test")&&!strcmp(EEPROM.buf.ssid,"test"));assert(strstr(wifiStorageError118,"rollback=OK"));failCommit=2;assert(!saveWifiCredentials("new","12345678"));assert(!strcmp(EEPROM.buf.ssid,"test")&&strstr(wifiStorageError118,"rollback=FAILED"));assert(!saveWifiCredentials("new","123"));assert(strstr(wifiStorageError118,"Invalid"));mirrorOk=false;assert(saveWifiCredentials("new","12345678"));assert(!strcmp(persisted.ssid,"new")&&settingsWriteFailures==1);}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'wifi.cpp';f.write_text(code);exe=f.with_suffix('');subprocess.run(['g++','-std=c++11','-I',str(root),'-fsanitize=undefined',str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('PASS: actual Wi-Fi credential write, unchanged record, rollback success/failure, invalid record and mirror error (mock EEPROM)')
