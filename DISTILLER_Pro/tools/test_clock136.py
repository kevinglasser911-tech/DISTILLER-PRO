#!/usr/bin/env python3
"""Exercise the production TFT status bar against simulated time and network changes."""
import subprocess
import tempfile
from pathlib import Path

src = (Path(__file__).resolve().parents[1] / 'DISTILLER_Pro.ino').read_text()
start = src.index('bool usableStaAddress(const IPAddress &ip){')
net = src[start:src.index('int8_t currentTopAlertState(){', start)]
start = src.index('static int tftMinute136(')
bar = src[start:src.index('\n}', src.index('void drawTopStatusBar(bool force){', start))+2]
prelude = r"""
#include <cassert>
#include <array>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <cstdint>
#include <string>
using IPAddress=std::array<uint8_t,4>;
constexpr int WL_CONNECTED=3;
struct {
  IPAddress sta={};
  bool connected=true;
  int status(){return connected?WL_CONNECTED:0;}
  IPAddress localIP(){return sta;}
  IPAddress softAPIP(){return {192,168,4,1};}
  int RSSI(){return -55;}
} WiFi;
bool wifiAPEnabled=true,titleChanged=true;
struct {bool showIp=true,showWifi=true,showBattery=true,blinkAlarm=true;} screenCfg;
struct {int utcQuarter=12;} tftNight;
uint32_t tick=0;
uint32_t millis(){return tick;}
time_t epoch=0;
#define time(ptr) epoch
const char *customTitle="DISTILLER PRO";
int severity=0,writes=0;
int8_t currentTopAlertState(){return severity;}
struct {bool stale=false;} sensorLink112[3];
bool channelMonitored(int ch){return ch<2;}
bool channelFound(int){return true;}
bool channelReadOk(int){return true;}
float channelTemperature(int){return -7.7f;}
bool validTemperature(float){return true;}
bool updateTftBatteryLevel(){return false;}
void drawPhoneWifi136(int){}
void drawPhoneBattery136(){}
int uiColor(int c){return c;}
enum { RED=1,GREEN=2,ORANGE=3,u8g2_font_6x12_t_cyrillic=4 };
int uiHeader(){return 1;} int uiText(){return 2;} int uiMuted(){return 3;}
int uiBorder(){return 4;} int uiAccent(){return 5;}
void applyDisplayFont(){}
std::string shownIp,shownClock,summary;
struct {
  void setFont(int){}
  int getUTF8Width(const char* s){return strlen(s)*6;}
} u8g2;
struct {
  void fillRect(int x,int y,int w,int h,int){
    assert(x>=0&&y>=0&&x+w<=320&&y+h<=40);
    if(x<=9&&x+w>9&&y<=34&&y+h>34)shownIp.clear();
  }
  void setCursor(int x,int y){assert(x==9&&y==4);}
  void print(const char* s){shownClock=s;}
  void setTextSize(int){} void setTextColor(int,int){}
  void drawFastHLine(int,int,int,int){} void drawFastVLine(int,int,int,int){}
  void drawLine(int,int,int,int,int){} void drawPixel(int,int,int){}
} tft;
void russianText(int x,int y,const char *s,int,int){
  assert(y==34);
  if(x==9){assert(x+6*strlen(s)<=151);shownIp=s;++writes;}
  else{assert(x>=154);summary=s;}
}
void uiLabel(int x,int y,int,const char *s,int,int){if(x==9&&y==34)shownIp=s;}
"""
tests = r"""
int main(){
  constexpr time_t midnight=1735689600;
  assert(tftMinute136(0,0)==-1 && tftMinute136(midnight,57)==-1);
  assert(tftMinute136(midnight,-48)==720 && tftMinute136(midnight,56)==840);
  assert(tftMinute136(midnight,22)==330 && tftMinute136(midnight,-1)==1425);
  drawTopStatusBar(true);
  assert(shownClock=="--:--"&&shownIp=="IP 192.168.4.1");
  WiFi.sta={192,168,100,254};epoch=midnight-60;
  tick+=500;drawTopStatusBar(false);
  assert(shownClock=="02:59"&&shownIp=="IP 192.168.100.254"&&writes==2);
  epoch+=60;severity=2;
  for(int n=0;n<6;n++){tick+=500;drawTopStatusBar(false);}
  assert(shownClock=="03:00"&&writes==2&&shownIp=="IP 192.168.100.254");
  assert(summary=="АВАРИЯ 2/2");
  screenCfg.showWifi=false;drawTopStatusBar(true);
  assert(shownIp=="IP 192.168.100.254");
  WiFi.connected=false;tick+=500;drawTopStatusBar(false);
  assert(shownIp=="IP 192.168.4.1");
  WiFi.sta={};wifiAPEnabled=false;tick+=500;drawTopStatusBar(false);
  assert(shownIp=="НЕТ СЕТИ");
  screenCfg.showIp=false;wifiAPEnabled=true;drawTopStatusBar(true);
  assert(shownIp.empty());
}
"""
with tempfile.TemporaryDirectory() as tmp:
    main = Path(tmp) / 'main.cpp'
    main.write_text(prelude + net + bar + tests)
    subprocess.run(['g++', '-std=c++17', str(main), '-o', tmp+'/test'], check=True)
    subprocess.run([tmp+'/test'], check=True)
print('PASS: clock, UTC offsets, IP address across STA, AP, alarm and display changes')
