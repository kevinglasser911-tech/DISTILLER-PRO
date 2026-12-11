#!/usr/bin/env python3
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'DISTILLER_Pro.ino').read_text()
fn=src[src.index('static bool saveWifiCredentials('):src.index('void loadApPrefs()',src.index('static bool saveWifiCredentials('))]
load=src[src.index('void loadNetworkSettings(){'):src.index('void saveDisplayFontSettings()',src.index('void loadNetworkSettings(){'))]
code=r'''
#include <cassert>
#include <cstring>
#include <cstdio>
#include <string>
#include <cstdint>
#include "StorageTypes.h"
constexpr uint32_t WIFI_STORE_MAGIC=42;constexpr int WIFI_STORE_ADDR=128,FONT_STORE_ADDR=232;
using esp_err_t=int;constexpr int ESP_OK=0,ESP_ERR_NVS_NOT_FOUND=1,ESP_ERR_INVALID_SIZE=2;
struct String:std::string {using std::string::string;void toCharArray(char* p,size_t n)const{snprintf(p,n,"%s",c_str());}};
bool validWifiStore(const WifiStore& w){return w.magic==WIFI_STORE_MAGIC&&w.ssid[0]&&w.ssid[32]==0&&w.password[63]==0;}
struct {WifiStore data{};void put(int,const WifiStore& n){data=n;}void get(int,WifiStore& n){n=data;}void get(int,uint8_t& n){n=0;}} EEPROM;
struct {void println(const char*){}} Serial;
bool wifiIndependent124=false,wifiPrimaryPending124=false,independentOK=true,primaryOK=true,legacyOK=true;
char wifiStorageError118[192]="",storageLastError118[160]="readback: ESP_ERR_NVS_NOT_FOUND";
unsigned settingsWriteFailures=0,primaryWrites=0,independentWrites=0,legacyWrites=0;
WifiStore disk{},legacyDisk{};String homeSSID,homePassword;bool wifiStaConfigured=false;uint8_t displayFontChoice=0;esp_err_t readResult=ESP_OK;
struct Preferences {bool begin(const char*,bool){return true;}size_t getBytesLength(const char*){return sizeof(WifiStore);}size_t getBytes(const char*,void* p,size_t n){memcpy(p,&legacyDisk,n);return n;}void end(){}};
esp_err_t readWifiIndependent124(WifiStore& w){w=disk;return readResult;}
void storageFailure118(const char*,esp_err_t){++settingsWriteFailures;}
bool storageBlob119(const char*,const char* key,const void* ptr,size_t n){assert(n==sizeof(WifiStore));if(!strcmp(key,"wifi124")){++independentWrites;if(!independentOK)return false;memcpy(&disk,ptr,n);return true;}++legacyWrites;return legacyOK;}
bool persistEeprom(){++primaryWrites;return primaryOK;}
'''+fn+load+r'''
int main(){
 independentOK=false;assert(!saveWifiCredentials("home","password")&&primaryWrites==0&&!wifiIndependent124);
 independentOK=true;primaryOK=false;assert(saveWifiCredentials("home","password")&&wifiIndependent124&&wifiPrimaryPending124&&primaryWrites==1&&legacyWrites==0&&!strcmp(disk.ssid,"home"));
 primaryOK=true;assert(saveWifiCredentials("new","password")&&!wifiPrimaryPending124&&primaryWrites==2&&legacyWrites==1&&!strcmp(disk.ssid,"new"));
 legacyOK=false;assert(saveWifiCredentials("third","password")&&!wifiPrimaryPending124&&!strcmp(disk.ssid,"third"));
 WifiStore newest=disk;EEPROM.data={};wifiIndependent124=false;wifiPrimaryPending124=false;loadNetworkSettings();assert(wifiStaConfigured&&homeSSID=="third"&&wifiIndependent124&&wifiPrimaryPending124&&!strcmp(EEPROM.data.ssid,"third"));
 // A valid but older primary record must not override an independently saved record.
 EEPROM.data.magic=WIFI_STORE_MAGIC;strcpy(EEPROM.data.ssid,"old");loadNetworkSettings();assert(homeSSID=="third");
 readResult=ESP_ERR_INVALID_SIZE;loadNetworkSettings();assert(!wifiStaConfigured&&homeSSID.empty());
 readResult=ESP_ERR_NVS_NOT_FOUND;EEPROM.data={};legacyDisk=newest;loadNetworkSettings();assert(wifiStaConfigured&&homeSSID=="third");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'wifi.cpp';p.write_text(code);out=p.with_suffix('')
 subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(out)],check=True)
 subprocess.run([str(out)],check=True)
print('PASS: independent Wi-Fi readback failure, primary EEPROM failure, no rollback write, success and legacy mirror failure')
