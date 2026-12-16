#!/usr/bin/env python3
"""Exercise the actual TFT and dashboard edit handlers, with host substitutes for hardware."""
from pathlib import Path
import subprocess, tempfile
root=Path(__file__).resolve().parents[1]
src=(root/'DISTILLER_Pro.ino').read_text()
def function(name):
 i=src.index('void '+name+'{')
 return src[i:src.index('\n}',i)+2]+'\n'
stub=r'''
#include "settings_guard110.h"
#include <cstdint>
#include <cstdio>
#include <string>
#include <cstring>
#include <ctime>
#include <cassert>
uint32_t tftDraftRevision;
int menuAlertKey=-1;
const char* menuTitle="КАЛИБРОВКА";
uint8_t states[3]={1,3,1};
bool critical=false;
bool batteryCritical(){return critical;}
uint8_t channelUiState(uint8_t c){return states[c];}
uint16_t uiHeader(){return 1;}uint16_t uiText(){return 2;}
std::string header,footer;
int updates=0;
void uiLabel(int,int,int,const char* text,int,int){header=text;++updates;}
bool browserHasRevision=false;
bool requestHasCurrentRevision(){return false;}
struct Settings { char name1[25]="T1",name2[25]="T2"; float warning1=50,alarm1=80,offset1=0, warning2=60,alarm2=70,offset2=0; } cfg;
struct Sensor3Store{char name[25]="T3";float warning=30,alarm=50,offset=0;} sensor3Cfg;
struct String:std::string {String(const char* x):std::string(x){} void trim(){} };
struct Server {
 int code=0;
 bool hasArg(std::string k){return (browserHasRevision&&k=="revision")||k=="channel"||k=="name";}
 String arg(std::string k){return (browserHasRevision&&k=="revision")||k=="channel"?"1":"T1";}
 void send(int c,const char*,const char*){code=c;}
} webServer;
bool requireUiRequest(){return true;}
bool readFloatArg(std::string k,float& v,int,int){v=k=="warning"?50:75;return true;}
unsigned settingsWriteFailures=0,settingsRevision=1;
int saves=0,mainDraws=0;
void saveSettings(){saves++;settingsRevision++;}
void saveSensor3Settings(){saves++;settingsRevision++;}
void addWebEvent(const char*,int){}
bool editingWarning=false,valueEditing=false,screenBlanked=false,screenAutoDim=false;
float valueDraft;
int valueFocus,alarmChannel=0;
void drawScreenFooter(const char* t){footer=t;}
void drawChannelDetail(){}void drawValueNumber(){}void drawAlarm(){}void drawOffset(){}
void drawMainStatic(){mainDraws++;}void updateMainDisplay(){mainDraws++;}
void drawMainTimer(){} void drawMenu(){}void drawSubmenu(){}void drawDisplayPage(){}void drawDisplayGroup(){}void drawDisplayChoice(){}
struct { int sleepCode=0,returnCode=1;bool autoDim=true;}screenCfg;
struct{void fillScreen(int){} void fillRect(int,int,int,int,int){}}tft;
int displayIdleTimes[]={0},displayReturnTimes[]={0,15};
uint32_t lastUiActivity=0,lastDisplay=0;unsigned millis(){return 120000;}
int currentTopAlertState(){return 2;}int tftNight;bool isTftNight(time_t,int){return false;}bool tftNightActive=false;
'''
src2=stub+next(s for s in src.splitlines() if s.startswith('enum Page'))+'\nPage page=PAGE_ALARM;\n'
src2+=src[src.index('float *channelOffsetPtr(uint8_t c) {'):src.index('float channelTemperature(uint8_t c) {')]
for n in ['beginValueEdit()', 'saveValueEdit()', 'updateValueDraft(int delta)', 'handleQuickThresholdPost()']:src2+=function(n)
src2+=function('refreshMenuAlert()')
src2+='void menuGoMain(){page=PAGE_MAIN;updateMainDisplay();}\nvoid loopDisplay(){\n'+src[src.index('  const uint32_t idle=',src.index('void loop()')):src.index('  }else {\n    if(!maintenanceDrawn121)')]+'}\n'
src2+='''
int main(){
  beginValueEdit();updateValueDraft(1);assert(valueDraft==80.5f);
  handleQuickThresholdPost();assert(webServer.code==200 && cfg.alarm1==75 && saves==1);
  saveValueEdit();assert(cfg.alarm1==75 && saves==1 && !footer.empty());
  beginValueEdit();updateValueDraft(1);saveValueEdit();assert(cfg.alarm1==75.5f && saves==2);
  browserHasRevision=true;handleQuickThresholdPost();
  assert(webServer.code==409 && cfg.alarm1==75.5f && saves==2);
  for(Page p:{PAGE_ALARM,PAGE_OFFSET,PAGE_MODE,PAGE_BATTERY}){
    page=p;lastUiActivity=0;lastDisplay=0;menuAlertKey=0;updates=0;
    loopDisplay();assert(page==p && header=="АВАРИЯ 2" && updates==1);
    loopDisplay();assert(updates==1);
    states[1]=0;loopDisplay();assert(header=="СБОЙ ДАТЧИКА 2");
    states[1]=1;critical=true;loopDisplay();assert(header=="КРИТИЧЕСКИЙ ЗАРЯД");
    critical=false;loopDisplay();assert(header==menuTitle);states[1]=3;
  }
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'menu.cpp'
    p.write_text(src2)
    exe=p.with_suffix('')
    subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print('PASS: stale TFT and browser edits, active alarm in all editors, link loss, battery and header recovery')
