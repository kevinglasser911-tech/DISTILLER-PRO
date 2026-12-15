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


# Absolute uptime remains monotonic when the legacy 32-bit millisecond clock wraps.
firmware=(root/'DISTILLER_Pro.ino').read_text()
a=firmware.index('static uint32_t uptimeSeconds133(){')
b=firmware.index('\n',a)
uptime_code=firmware[a:b]
cpp=r'''#include <cassert>
#include <cstdint>
int64_t tick=0;
int64_t esp_timer_get_time(){return tick;}
'''+uptime_code+r'''
int main(){
 tick=0;assert(uptimeSeconds133()==0);
 tick=4294967295000LL;assert(uptimeSeconds133()==4294967);
 const uint32_t start=uptimeSeconds133();
 tick=4294970000000LL;assert(uptimeSeconds133()==4294970);
 assert(uptimeSeconds133()-start==3);
 tick=8640000000000LL;assert(uptimeSeconds133()==8640000);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'uptime.cpp';p.write_text(cpp);exe=Path(d)/'uptime'
 subprocess.run(['g++','-std=c++11',str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
assert 'a.uptime=uptimeSeconds133()' in (root/'ha_mqtt.h').read_text()
assert 'processArchiveStarted = archiveNow;' in firmware
assert 'rr.duration=archiveNow-runArchiveStarted;' in firmware
assert 'e.seconds = uptimeSeconds133();' in firmware
print('PASS: monotonic uptime, 49.7-day rollover, archive and Home Assistant source integration')
