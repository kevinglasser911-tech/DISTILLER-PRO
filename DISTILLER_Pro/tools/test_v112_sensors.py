#!/usr/bin/env python3
"""Native production sensor state machine and integration with the polling function."""
from pathlib import Path
import tempfile,subprocess,re
root=Path(__file__).resolve().parents[1]
ino=(root/'DISTILLER_Pro.ino').read_text()
poll=ino[ino.index('void updateSensors() {'):ino.index('\n// ============================================================',ino.index('void updateSensors() {'))]
code=r'''
#include <cassert>
#include <cmath>
#include <cstdint>
#include "sensor_link112.h"
int main(){
 SensorLink112 a,b;
 assert(a.sample(-1,1500)&&a.fresh(1500));assert(b.sample(55,1500));
 assert(!b.sample(-127,3000)&&b.fresh(3000)&&b.stale&&b.errors==1);
 assert(a.sample(-1.25,3000)&&!a.stale);
 assert(b.sample(56,4500)&&!b.stale&&b.outages==0);
 assert(!b.sample(-127,6000));assert(!b.sample(NAN,7500));assert(!b.sample(-127,9000));
 assert(!b.fresh(9000)&&b.fault&&b.outages==1&&b.errors==4&&b.lastRaw==56);
 assert(!b.sample(57,10500)&&b.fault&&b.recovery==1);
 assert(!b.sample(-127,12000)&&b.recovery==0&&b.outages==1);
 assert(!b.sample(57,13500));assert(b.sample(58,15000)&&b.lastOutageMs==6000&&!b.fault);
 assert(!b.sample(85,16500)&&b.rejected85==1&&b.lastRaw==58);
 assert(b.sample(58,18000)&&b.lastRaw==58);
 assert(!b.sample(85,19500));assert(b.sample(85,21000));assert(b.sample(85,22500));
 assert(!b.fresh(28501));b.expire(28501);assert(b.fault);
 assert(!b.sample(85,30000));assert(!b.sample(85,31500));assert(b.sample(85,33000));
 SensorLink112 boot;assert(!boot.sample(85,800));assert(boot.sample(85,2300));
 SensorLink112 wrap;assert(wrap.sample(-55,UINT32_MAX-100));assert(wrap.fresh(100));assert(wrap.sample(125,200));assert(!wrap.sample(125.1f,1700));
 SensorLink112 zero;assert(zero.sample(0,0)&&zero.fresh(0));
 SensorLink112 timeout;assert(timeout.sample(23,100));timeout.expire(6100);assert(timeout.fresh(6100));timeout.expire(6101);assert(!timeout.fresh(6101));assert(!timeout.sample(23,6500));assert(timeout.sample(23,8000));
}
'''
# The actual firmware polling code compiled with fake bus/time/ROMs, not an imitation.
stub=r'''
#include <cassert>
#include <cstdint>
#include <cmath>
#include "sensor_link112.h"
static unsigned long clockNow=0;unsigned long millis(){return clockNow;}
#define DEVICE_DISCONNECTED_C -127.0f
static SensorLink112 sensorLink112[3];static uint32_t sensorSampleSeq110=0;static bool sensorSampleValid110[3]={};static float sensorSampleRaw110[3]={};
static bool sensorReadOk[3]={},sensor1Found=false,sensor2Found=true,sensor3Found=false;static uint8_t sensorReadFailures[3]={},sensorMissingScans[3]={};
static float temp1=-127,temp2=-127,temp3=-127;static unsigned long lastValidRead1=0,lastValidRead2=0,lastValidRead3=0,lastScan=0,lastConversion=0,conversionStarted=0;static bool conversionPending=false,sensorScanRequested=false;
static uint8_t rom[3][8]={{1},{2},{0}};uint8_t *sensorRom(uint8_t i){return rom[i];}bool addressEmpty(uint8_t *r){return !r[0];}bool channelMonitored(uint8_t i){return i<2;}bool channelFound(uint8_t i){return i==0?sensor1Found:i==1?sensor2Found:sensor3Found;}
static struct {float offset1=0,offset2=0;}cfg;static struct {float offset=0;}sensor3Cfg;
static float readings[2]={-1,55};static unsigned reads[2]={},requests=0,scans=0;static bool failFirst=false;static struct {void requestTemperatures(){++requests;}float getTempC(uint8_t *r){unsigned i=r[0]-1;++reads[i];if(i==1&&failFirst){failFirst=false;return -127;}return readings[i];}}sensors;
static bool validTemperature(float t){return SensorLink112::rawValid(t);}void scanSensors(){++scans;assert(!conversionPending);}
'''
checks=r'''
void cycle(unsigned long t){clockNow=t;updateSensors();assert(conversionPending);clockNow=t+799;updateSensors();assert(conversionPending);clockNow=t+800;updateSensors();assert(!conversionPending);}
int main(){cycle(1500);assert(sensor1Found&&temp1==-1&&temp2==55&&reads[0]==1);failFirst=true;cycle(3000);assert(sensorLink112[1].retries==1&&sensorLink112[1].recoveredRetries==1&&sensorLink112[1].errors==0);
 readings[1]=-127;cycle(4500);cycle(6000);cycle(7500);assert(sensorLink112[1].fault&&temp2==55&&sensorLink112[0].fresh(clockNow));sensor2Found=false;readings[1]=56;cycle(9000);assert(sensor2Found&&!sensorLink112[1].online);cycle(10500);assert(sensorLink112[1].online&&temp2==56);assert(!sensorLink112[2].hasGood&&sensorLink112[2].errors==0);}
'''
with tempfile.TemporaryDirectory() as d:
 for name,src in [('state',code),('poll',stub+poll+checks)]:
  p=Path(d)/f'{name}.cpp';p.write_text(src);exe=Path(d)/name;subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'sensors.getTempC(sensorRom(i))' in poll
assert 'if(channelMonitored(c))out[count++]=c;' in ino
assert 'sensorLink112[c]=SensorLink112();' in ino
assert 'if((st==0||st==4)&&(oldStates[c]==0||oldStates[c]==4))' in ino
print('PASS: native per-ROM state and actual polling: negative/zero/endpoints, missed ROM, retry, independent failures, recovery, 85 C, freshness, rollover, empty slot')
