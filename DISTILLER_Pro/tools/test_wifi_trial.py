#!/usr/bin/env python3
"""Compile actual Wi-Fi setup branch with fake clock, Wi-Fi and storage."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'DISTILLER_Pro.ino').read_text()
constants=s[s.index('static const uint8_t WIFI_TRIAL_MAX_ATTEMPTS'):s.index('unsigned long webWifiScanStartMs')]
health=s[s.index('bool homeWifiConnectedNow() {'):s.index('unsigned long loopLastStart')]
trial=s[s.index('  if(wifiTrial) {',s.index('void maintainHomeWifi() {')):s.index('  if(connected) {\n    wifiStaConnected=true',s.index('void maintainHomeWifi() {'))]
code=r'''#include <string>
#include <cassert>
#include <cstdint>
using std::string;
struct IPAddress {uint32_t val; IPAddress(int a=0,int b=0,int c=0,int d=0):val((uint32_t(a)<<24)|(uint32_t(b)<<16)|(uint32_t(c)<<8)|uint32_t(d)){} bool operator!=(const IPAddress&o)const{return val!=o.val;} bool operator==(const IPAddress&o)const{return val==o.val;}};
enum wl_status_t{WL_DISCONNECTED,WL_CONNECTED}; const int WIFI_AP=2,WIFI_AP_STA=3;
struct FakeWifi {bool up=false,autoReconnect=true; int attempts=0; IPAddress ip; string ssid; wl_status_t status(){return up?WL_CONNECTED:WL_DISCONNECTED;} IPAddress localIP(){return ip;} IPAddress softAPIP(){return IPAddress(192,168,4,1);} int getMode(){return WIFI_AP_STA;} bool mode(int){return true;} void setSleep(bool){} void setAutoReconnect(bool b){autoReconnect=b;} void disconnect(bool){up=false;ip=IPAddress();} void begin(const char*s,const char*){++attempts;ssid=s;} string SSID(){return ssid;} } WiFi;
bool wifiTrial,trialStarted,wifiStaConfigured,storeOK; uint32_t trialAt,trialGoodAt,trialAttemptAt,apEmptyAt,onlineAt,offlineAt; uint8_t trialAttempt; IPAddress trialGoodIp; string trialSSID,trialPassword,homeSSID,homePassword,wifiResult; int writes,restores; bool ensureBackupAP(){return true;} bool saveWifiCredentials(string,string){++writes;return storeOK;} void connectHomeNetwork(bool){++restores;} void addWebEvent(const char*,int){}
'''+constants+health+'\nvoid tick(uint32_t now){bool connected=homeWifiConnectedNow();\n'+trial+'\n}\n'+r'''
void start(bool old=true){WiFi=FakeWifi();wifiTrial=true;trialStarted=false;wifiStaConfigured=old;storeOK=true;trialAt=100;trialGoodAt=0;trialAttemptAt=0;trialAttempt=0;trialGoodIp=IPAddress();trialSSID="new";trialPassword="newpass";homeSSID="old";homePassword="oldpass";wifiResult="connecting";writes=restores=0;tick(450);assert(WiFi.attempts==1&&trialAttempt==1);}
void link(IPAddress ip){WiFi.up=true;WiFi.ip=ip;}
int main(){start();tick(22449);assert(WiFi.attempts==1);tick(22450);assert(WiFi.attempts==2);link(IPAddress(192,168,1,77));tick(23450);tick(26449);assert(writes==0);tick(26450);assert(writes==1&&!wifiTrial&&wifiResult=="success"&&homeSSID=="new"&&WiFi.autoReconnect);
start();tick(22450);tick(44450);assert(trialAttempt==3&&WiFi.attempts==3);tick(66450);assert(!wifiTrial&&wifiResult=="failed"&&writes==0&&restores==1&&homeSSID=="old");
start(false);tick(22450);tick(44450);tick(66450);assert(!wifiTrial&&restores==0&&!wifiStaConfigured);
start();link(IPAddress(192,168,4,1));tick(1450);assert(!trialGoodAt);link(IPAddress());tick(2450);assert(!trialGoodAt);link(IPAddress(192,168,1,40));tick(3450);link(IPAddress(192,168,1,41));tick(5450);tick(6450);assert(!writes);tick(8450);assert(writes==1);
start();storeOK=false;link(IPAddress(192,168,1,70));tick(1450);tick(4450);assert(!wifiTrial&&wifiResult=="storage_failed"&&restores==1&&homeSSID=="old");
start();link(IPAddress(192,168,1,50));tick(21450);tick(22450);assert(WiFi.attempts==1);tick(24450);assert(writes==1);}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'wifi.cpp';p.write_text(code);exe=Path(d)/'wifi';subprocess.run(['g++','-std=c++11',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('PASS: actual setup branch, second attempt success, three failures, no previous network, stable DHCP, AP IP rejection, storage failure, late DHCP')


# Compile the production scan-expiry routine against a controlled SDK.
scan = s[s.index('static void expireWifiScan133(uint32_t now) {'):s.index('void maintainHomeWifi() {')]
scan_code = r'''#include <cassert>
#include <cstdint>
bool webWifiScanStarted=false;
uint32_t webWifiScanStartMs=0;
struct FakeScan {
  int result=-1,deleted=0;
  int scanComplete(){return result;}
  void scanDelete(){++deleted;result=-2;}
} WiFi;
int stops=0;
int esp_wifi_scan_stop(){++stops;return 0;}
'''+scan+r'''
int main(){
  expireWifiScan133(100000);assert(stops==0&&WiFi.deleted==0);
  webWifiScanStarted=true;webWifiScanStartMs=100000;
  expireWifiScan133(129999);assert(stops==0&&webWifiScanStarted);
  expireWifiScan133(130000);assert(stops==1&&webWifiScanStarted&&WiFi.deleted==0);
  expireWifiScan133(134999);assert(stops==1&&webWifiScanStarted);
  expireWifiScan133(135000);assert(stops==2&&webWifiScanStarted);
  WiFi.result=3;expireWifiScan133(135001);assert(!webWifiScanStarted&&WiFi.deleted==1);
  webWifiScanStarted=true;webWifiScanStartMs=200000;WiFi.result=2;
  expireWifiScan133(230000);assert(stops==2&&!webWifiScanStarted&&WiFi.deleted==2);
  webWifiScanStarted=true;webWifiScanStartMs=0xfffffff0u;WiFi.result=-2;
  expireWifiScan133(29983);assert(webWifiScanStarted);
  expireWifiScan133(29984);assert(!webWifiScanStarted&&WiFi.deleted==3);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'scan.cpp';p.write_text(scan_code);exe=Path(d)/'scan'
 subprocess.run(['g++','-std=c++11',str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
route=s[s.index('webServer.on("/api/wifi/scan"'):s.index('webServer.on("/api/wifi/connect"')]
assert 'onlineOtaBusy||onlineOtaWriting||otaStarted||otaSeen||otaRebootAt||wifiTrial||apPendingAction' in route
assert 'webWifiScanStarted=(n==-1||n>=0)' in route
assert 'if(!WiFi.mode(' in route
assert 'expireWifiScan133(now);' in s
print('PASS: Wi-Fi scan expiry, bounded stop requests, completion, clock wrap, maintenance guards')
