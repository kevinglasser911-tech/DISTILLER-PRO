#!/usr/bin/env python3
"""Native test of the actual MQTT serializers (no ESP32 or broker)."""
from pathlib import Path
import subprocess,tempfile,json
root=Path(__file__).resolve().parents[1]
code=r'''#include "ha_payload.h"
#include <cassert>
int main(){
 assert(haThresholdState(false,false,false)==-1);assert(haThresholdState(true,true,false)==-1);assert(haThresholdState(true,true,true)==1);assert(haThresholdState(true,false,false)==0);
 HaSample a={};a.t[0]=785;a.t[1]=INT16_MIN;a.t[2]=-123;a.rate[0]=INT16_MIN;a.rate[1]=123;a.battery=88;a.voltage=4123;a.mode=2;a.alarm=1;a.warning=-1;a.fault=0;a.processSeconds=1234;strcpy(a.names[0],"Куб \"A\" \\");
 char t[128],p[800];const char* id="distiller_123456abcdef";const char* state="distiller/distiller_123456abcdef/state";const char* avail="distiller/distiller_123456abcdef/availability";
 for(unsigned i=0;i<HA_ENTITY_COUNT;i++){assert(haDiscovery(i,id,state,avail,a,15,t,sizeof(t),p,sizeof(p)));assert(strlen(t)+strlen(p)+7<=1024);puts(t);puts(p);}assert(haPayload(a,p,sizeof(p)));puts(p);a.voltage=-1;a.battery=-1;a.alarm=-1;a.mode=0;assert(haPayload(a,p,sizeof(p)));puts(p);assert(!haPayload(a,p,8));assert(!haDiscovery(HA_ENTITY_COUNT,id,state,avail,a,15,t,sizeof(t),p,sizeof(p)));}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'test.cpp';f.write_text(code);exe=Path(d)/'test';subprocess.run(['g++','-std=c++11','-I',str(root),str(f),'-o',str(exe)],check=True);lines=subprocess.check_output([exe],text=True).splitlines()
assert len(lines)==62
configs=[json.loads(x) for x in lines[1:60:2]];topics=lines[:60:2];data=json.loads(lines[60]);missing=json.loads(lines[61]);assert len({x['unique_id'] for x in configs})==30
old='t1 t2 t3 battery rssi heap pause uptime rate1 rate2 rate3 sensor1 sensor2 sensor3 ready mode'.split();assert [t.split('/')[-2] for t in topics[:16]]==old
assert all(t.startswith('homeassistant/sensor/') for t in topics[:19]);assert all(t.startswith('homeassistant/binary_sensor/') for t in topics[19:24]);assert all(t.startswith('homeassistant/sensor/') for t in topics[24:]);assert all(x['expire_after']==55 for x in configs)
assert configs[0]['name']=='Куб "A" \\' and data['t1']==78.5 and data['t2'] is None and data['t3']==-12.3 and data['voltage']==4.123 and data['alarm']==1 and data['warning'] is None and data['fault']==0 and data['mode_text']=='Отбор' and data['process_seconds']==1234
assert missing['voltage'] is None and missing['battery'] is None and missing['alarm'] is None
print('PASS: 30 discovery JSON payloads; stable IDs; MQTT packet size; null/negative/decimal values; alarm tri-state; escaping')
