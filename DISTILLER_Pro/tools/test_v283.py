#!/usr/bin/env python3
"""Chromium mock integration: stale data, queue, battery, mobile layout and local event search."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re, os
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=''';const baseFetch=window.fetch;window.online283=true;window.requests283=[];window.active283=0;window.maxActive283=0;window.status283={uptime:500,mode:'ОЖИДАНИЕ',timer:'00:00:00',wifiRssi:-45,heapTotal:200000,heapFree:100000,loopGapMax:200,displaySensorCount:3,sensors:[1,2,3].map(channel=>({channel,name:'Датчик '+channel,monitored:true,required:true,installed:true,found:true,readOk:true,temperature:23+channel,warning:80,alarm:90,state:'НОРМА'})),battery:{ok:true,sensorOk:true,voltage:4,percent:85},smartState:[2,2,2],smartReady:true};window.fetch=async(u,o={})=>{requests283.push(u);active283++;maxActive283=Math.max(maxActive283,active283);try{if(u==='/api/slow283')await new Promise(r=>setTimeout(r,120));if(u==='/api/status')return new Response(JSON.stringify(status283),{status:online283?200:503});return await baseFetch(u,o);}finally{active283--;}};Object.defineProperty(window,'localStorage',{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})()});'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,360,390,760,1280]:
  page=b.new_page(viewport={'width':w,'height':844},has_touch=w<=760,is_mobile=w<=760);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
  page.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));page.wait_for_function('fresh283() && apiPending===0');page.evaluate('clearInterval(updateTimer)')
  assert page.locator('#batteryPercent').inner_text()=='≈ 85%';assert page.locator('#editMode').is_enabled()
  page.evaluate('delete status283.battery.percent;update()');page.wait_for_function("document.getElementById('batteryPercent').textContent==='—%'");assert page.locator('#batteryVoltage').inner_text()=='4.00 В';assert page.locator('#batteryTrack').get_attribute('aria-valuenow') is None
  page.evaluate('online283=false;update()');page.wait_for_function('telemetryStale283');assert page.locator('#editMode').is_disabled();assert page.locator('#resetTimer280').is_disabled();assert page.locator('#staleDataNote').is_visible();assert page.locator('[data-tag=link-lost-283]').count()==1
  page.evaluate('online283=true;status283.battery.percent=85;update()');page.wait_for_function('fresh283()');assert page.locator('#editMode').is_enabled();assert not page.locator('#staleDataNote').is_visible();assert page.locator('[data-tag=link-lost-283]').count()==0
  page.wait_for_function('apiPending===0');r=page.evaluate('''async()=>{requests283=[];const a=apiFetch('/api/slow283');const b=apiFetch('/api/events');const c=apiFetch('/api/events');const d=apiFetch('/api/status');await Promise.all([a,b,c,d]);return requests283.slice()}''');assert r==['/api/slow283','/api/status','/api/events'],r;assert page.evaluate('maxActive283')==1
  assert page.locator('#analyticsToggle283').get_attribute('aria-expanded')=='false';page.locator('#analyticsToggle283').click();assert page.locator('#analyticsToggle283').get_attribute('aria-expanded')=='true';page.locator('#analyticsToggle283').click()
  assert page.evaluate('document.documentElement.scrollWidth')<=w+1,(w,'dashboard')
  if w==390:page.screenshot(path='/tmp/dp283-dashboard.png',full_page=True)
  page.locator('[data-page=events]').click();page.wait_for_function('eventCache.length===3');assert page.locator('#eventSearch283').count()==0;assert page.locator('#eventList .event').count()==3
  page.locator('[data-page=history]').click();page.wait_for_function('historyCache.length>0');page.locator('#zoomIn').click();assert page.evaluate('chartZoom')==2
  if w<=760:
   page.evaluate('''()=>{const c=$('historyChart'),r=c.getBoundingClientRect();function ev(type,x){const e=new Event(type,{bubbles:true,cancelable:true});Object.defineProperty(e,'touches',{value:[{clientX:x,clientY:r.top+50}]});c.dispatchEvent(e)}ev('touchstart',r.left+30);ev('touchmove',r.left+120);ev('touchend',r.left+120)}''');assert page.evaluate('chartOffset')>0
  assert page.evaluate('document.documentElement.scrollWidth')<=w+1,(w,'history')
  page.locator('[data-page=settings]').click();page.locator('.settings-search').fill('калибровка');assert page.locator('.setting-row:visible').count()>0
  assert not errors,errors
  print('PASS',w,'battery missing value, offline/recovery, queue priority/coalescing, collapse, event search, chart, layout',flush=True);page.close()
 b.close()
