from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'web_source.html').read_text()
demo=(root.parent/'docs/demo/index.html').read_text()
a=src.index('function controllerPanelIp(')
b=src.index("document.querySelectorAll('.ctrl-diag')",a)
fragment=src[a:b]
assert fragment in demo, 'Demo health logic differs from firmware'
assert src.count('data-controller-ip') >= 3
assert 'renderControllerHealth(null)' in src
mock=r'''
const assert=require('node:assert/strict');
const location={hostname:'192.168.1.152'};
function node(){return {textContent:'—',style:{},dataset:{},attrs:{},setAttribute(k,v){this.attrs[k]=v}}}
function card(){
 const dot=node(), wifi=node(), arcs=[0,1,2,3].map(i=>{const n=node();n.dataset.controllerArc=String(i);return n});
 wifi.querySelectorAll=()=>arcs;
 const groups={};for(const k of ['cpu','heap']){const g=node(),v=node(),ring=node();g.querySelector=s=>s==='[data-controller-value]'?v:ring;groups[k]={g,v,ring}}
 const el=node();el.querySelector=s=>s==='.ctrl-dot'?dot:s==='.ctrl-wifi'?wifi:groups[s.includes('"cpu"')?'cpu':'heap'].g;
 return {el,dot,wifi,arcs,groups}
}
const cards=[card(),card()],ips=[node(),node()];
const document={querySelectorAll:s=>s==='.controller-health'?cards.map(c=>c.el):ips};
'''
tests=r'''
const d={cpuLoad:18,heapFree:116000,heapTotal:200000,wifiRssi:-58,panelIp:'192.168.4.1'};
renderControllerHealth(d);
for(const c of cards){
 assert.equal(c.el.dataset.link,'online');
 assert.equal(c.groups.cpu.v.textContent,'18%');
 assert.match(c.groups.cpu.g.title,/приблизительная/);
 assert.equal(c.groups.heap.v.textContent,'42%');
 assert.equal(c.groups.cpu.ring.attrs['stroke-dashoffset'],'82');
 assert.equal(c.groups.heap.ring.style.opacity,'1');
 assert.equal(c.wifi.dataset.level,'good');
 assert.equal(c.arcs[3].style.opacity,'1');
}
assert(ips.every(x=>x.textContent==='192.168.1.152'));
renderControllerHealth({...d,cpuLoad:0,heapFree:0,wifiRssi:-85});
for(const c of cards){
 assert.equal(c.groups.cpu.v.textContent,'0%');
 assert.equal(c.groups.cpu.ring.style.opacity,'0');
 assert.equal(c.groups.heap.g.dataset.level,'bad');
 assert.equal(c.wifi.dataset.level,'bad');
 assert.equal(c.arcs[1].style.opacity,'.24');
}
renderControllerHealth({...d,cpuLoad:75,heapFree:300000});
assert.equal(cards[0].groups.cpu.g.dataset.level,'warn');
assert.equal(cards[0].groups.heap.v.textContent,'—');
renderControllerHealth(null);
for(const c of cards){
 assert.equal(c.el.dataset.link,'offline');
 assert.equal(c.groups.cpu.v.textContent,'—');
 assert.equal(c.groups.heap.v.textContent,'—');
 assert.equal(c.groups.cpu.ring.style.opacity,'0');
 assert(c.arcs.every(a=>a.style.opacity==='.24'));
}
renderControllerHealth({...d,cpuLoad:null,wifiRssi:null,wifiApEnabled:true});
assert.equal(cards[0].groups.cpu.v.textContent,'—');
assert.match(cards[0].wifi.title,/Точка доступа/);
location.hostname='distiller.local';
renderControllerHealth({...d,panelIp:'192.168.4.1'});
assert(ips.every(x=>x.textContent==='192.168.4.1'));
console.log('PASS: controller health, zero, thresholds, missing data, reconnection, synced IP and RSSI');
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'health.js'
 p.write_text(mock+fragment+tests)
 subprocess.run(['node',str(p)],check=True)

# Exercise the firmware's actual sampler, independent of browser refreshes.
ino=(root/'DISTILLER_Pro.ino').read_text()
status=ino[ino.index('String buildStatusJson() {'):]
assert status.index('statusHeapFree=ESP.getFreeHeap()') < status.index('json.reserve(')
assert 'json += statusHeapFree;' in status
sampler=ino[ino.index('static void healthCpuSample(){'):ino.index('#else',ino.index('static void healthCpuSample(){'))]
native=r'''
#include <cstdint>
#include <cassert>
#include <cstdio>
static uint32_t nowMs,healthLastMs,healthPrevTicks,healthPrevBusy,healthTicks,healthBusyTicks;
static int healthCpuPercent=-1;
static bool healthCpuAvailable=true;
static uint32_t millis(){return nowMs;}
#define portENTER_CRITICAL(m)
#define portEXIT_CRITICAL(m)
'''+sampler+r'''
int main(){
 assert(healthCpuValue()==-1);
 for(unsigned sec=1;sec<=60;++sec){
   nowMs+=1000;healthTicks+=1000;healthBusyTicks+=180;
   healthCpuSample();
   assert(healthCpuValue()==(sec==1?-1:18));
 }
 nowMs+=1000;healthTicks+=1000;healthBusyTicks+=1000;healthCpuSample();
 assert(healthCpuValue()==18);
 nowMs+=1000;healthTicks+=1000;healthBusyTicks+=1000;healthCpuSample();
 assert(healthCpuValue()==100);
 nowMs+=2000;healthTicks+=2000;healthCpuSample();assert(healthCpuValue()==0);
 // Counter rollover must not look like a CPU spike.
 nowMs=healthLastMs=healthTicks=healthPrevTicks=UINT32_MAX-850;
 healthBusyTicks=healthPrevBusy=UINT32_MAX-90;
 nowMs+=2000;healthTicks+=2000;healthBusyTicks+=360;healthCpuSample();
 assert(healthCpuValue()==18);
 nowMs+=2000;healthCpuSample();assert(healthCpuValue()==-1);
 puts("PASS: steady CPU, 1s reads, 2s sampling, 100% and 0%, rollover and missing ticks");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'health.cpp'
 p.write_text(native)
 subprocess.run(['g++','-std=c++11',str(p),'-o',str(p.with_suffix(''))],check=True)
 subprocess.run([str(p.with_suffix(''))],check=True)
