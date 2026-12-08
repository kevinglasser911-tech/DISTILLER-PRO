#!/usr/bin/env python3
"""Browser checks for simplified history, archive, events and storage (mock API)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,re
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+=''';const base121=window.fetch;let storage121={mounted:true,failed:false,archiveFailed:false,checkpoints:3,writeMs:0},storageHttp121=200,archive121=[{mode:1,active:true,startUptime:55,duration:62,peak1:36.4,peak2:null,peak3:null}],events121=[{level:0,text:'Запуск',s:10},{level:1,text:'Предупреждение',s:20},{level:2,text:'Авария',s:30}],calls121=[];window.fetch=async(u,o={})=>{calls121.push([u,o.method||'GET']);const reply=(x,status=200)=>new Response(JSON.stringify(x),{status});if(u==='/api/history/storage')return reply(storage121,storageHttp121);if(u==='/api/processes')return reply({records:archive121});if(u==='/api/compare')return reply({runs:[]});if(u==='/api/events/clear'){if(new URLSearchParams(o.body).get('confirm')!=='CLEAR_EVENTS')return reply({ok:false},400);events121=[];return reply({ok:true,persistent:true});}if(u==='/api/events')return reply({events:events121,uptime:500});return base121(u,o);};'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283()&&apiPending===0');p.evaluate('clearInterval(updateTimer)')
  def nav(key):
   p.evaluate("key=>document.querySelector('.nav [data-page='+key+']').click()",key);p.wait_for_function('apiPending===0');assert p.evaluate('document.documentElement.scrollWidth')<=w+1,(w,key)
  def run_poll(key):
   p.evaluate("key=>{const job=pollJobs118.get(key);if(!job.enabled())throw Error('poll disabled');return job.run()}",key);p.wait_for_function('apiPending===0')
  nav('events');p.wait_for_function('eventCache.length===3');assert p.locator('#eventList .event').count()==3;assert p.locator('#eventList .alarm').count()==1;assert p.locator('#eventList .warn').count()==1
  assert p.locator('#eventFilter,#eventSearch283,#eventGroup118,#eventExportFiltered118,#eventsExport,#eventsCsv29').count()==0
  p.once('dialog',lambda d:d.dismiss());p.locator('#eventsClear').click();assert p.evaluate('events121.length')==3
  p.once('dialog',lambda d:d.accept());p.locator('#eventsClear').click();p.wait_for_function('!eventsClearing&&!eventsLoading283&&eventCache.length===0');assert 'Пока нет событий' in p.locator('#eventList').inner_text();assert 'Журнал очищен' in p.locator('#eventsClearNotice').inner_text()
  p.evaluate("events121=[{level:0,text:'Новое событие',s:50}]");run_poll('events');assert 'Новое событие' in p.locator('#eventList').inner_text()
  p.locator('#eventUtilities .utility-link').click();p.wait_for_function('!archiveLoading121&&apiPending===0');assert '36.4 °C' in p.locator('#archiveList').inner_text();assert p.locator('#refreshArchive,#exportArchive,#refreshCompare').count()==0;assert p.evaluate("calls121.filter(x=>x[0]==='/api/compare').length")==0
  p.evaluate('archive121[0].duration=125');run_poll('archive');assert '2 мин 5 с' in p.locator('#archiveList').inner_text();p.locator('#compareDetails121 summary').click();p.wait_for_function("document.getElementById('compareRuns').textContent.includes('минимум два запуска')")
  p.evaluate('openSetting271(17)');p.locator('#diagAdvanced120 > summary').click();p.locator('#storageRefresh120').click();p.wait_for_function('!storageLoading121');assert p.locator('#storageStatus').inner_text()=='Автосохранение включено';assert p.locator('#storageInit').is_hidden();assert p.locator('#storageSave,#storageRefresh').count()==0
  p.evaluate('storage121.archiveFailed=true');p.locator('#storageRefresh120').click();p.wait_for_function('!storageLoading121');assert 'журнал и архив' in p.locator('#storageStatus').inner_text();assert p.locator('#storageInit').is_hidden()
  p.evaluate('storage121={mounted:false}');p.locator('#storageRefresh120').click();p.wait_for_function('!storageLoading121');assert p.locator('#storageInit').is_visible();assert 'могут потеряться' in p.locator('#storageStatus').inner_text();p.once('dialog',lambda d:d.dismiss());p.locator('#storageInit').click();assert p.evaluate("calls121.filter(x=>x[0]==='/api/history/storage'&&x[1]==='POST').length")==0
  p.evaluate('storageHttp121=500');p.locator('#storageRefresh120').click();p.wait_for_function('!storageLoading121');assert p.locator('#storageInit').is_hidden();assert 'Не удалось получить' in p.locator('#storageStatus').inner_text()
  nav('history');p.wait_for_function('historyCache.length>2');assert p.locator('#exportCsv,#chartPng,#chartLoadEvents118,#chartEvents118,#chartMarks118').count()==0;assert p.locator('#chartOptions121').get_attribute('open') is None;p.locator('#zoomIn').click();assert p.evaluate('chartZoom')==2;p.locator('#zoomReset').click();assert p.evaluate('chartZoom')==1
  assert not errors,errors;print('PASS',w,'all events, clear/cancel, automatic archive and event refresh, storage states, graph',flush=True);p.close()
 b.close()
