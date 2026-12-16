#!/usr/bin/env python3
"""Premium WEB browser tests against mock API. No real device writes."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re, os, json
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+=''';const base118=window.fetch;let personal118={title:'DISTILLER PRO',subtitle:'Stable',build:'',version:'',theme:0};let diag118={uptime:500,heap:50000,heapTotal:200000,wifiRssi:-45,resetReason:'9',ramLimited117:false,previousBootStage117:10,loopOver1000:2,bootHistory117:[{reason:1,stage:0},{reason:9,stage:10}],password:'secret-not-exported',sensor1:{temperature:24,address:'private',readOk:true}};let ota118={installed:'V1.1.8-C3',state:'available',version:'V1.1.10-C3',available:true,busy:false,auto:true,includeRC:true,releases:[{tag:'V1.1.10-RC',version:'V1.1.10-C3',prerelease:true,order:1,fits:true,shaAvailable:true},{tag:'V1.1.8',version:'V1.1.8-C3',prerelease:false,order:0,fits:true,shaAvailable:true}],bootId:1};let calls118=[];window.fetch=async(u,o={})=>{calls118.push([u,o.method||'GET']);const path=u.split('?')[0];if(path==='/api/personalization'){if(o.method==='POST'){personal118={...Object.fromEntries(new URLSearchParams(o.body))};return new Response('{"ok":true}');}return new Response(JSON.stringify(personal118));}if(path==='/api/diagnostics')return new Response(JSON.stringify(diag118));if(path==='/api/history')return new Response(JSON.stringify({eventOffset:1000,points:Array.from({length:18},(_,i)=>({s:1000+i*30,t1:23+i/10,t2:30,t3:null}))}));if(path==='/api/ota/online')return new Response(JSON.stringify(ota118));return base118(u,o);};'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,390,760,1280]:
  p=b.new_page(viewport={'width':w,'height':844},has_touch=w<=760,is_mobile=w<=760,accept_downloads=True);p.set_default_timeout(6000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283() && apiPending===0');
  # check real scheduler runs only one operation at a time; no more than existing status interval.
  if w==320:
   p.evaluate('calls118=[]');p.wait_for_timeout(4500);assert 1<=p.evaluate("calls118.filter(x=>x[0]==='/api/status').length")<=3
  # Keep the mock device sending telemetry while exercising slower viewports.
  def nav(key):
   if w<=760 and key not in ['dashboard','history','events','settings']:
    p.locator('#mobileMenuOpen').click();p.locator('[data-menu-page='+key+']').click()
   else:p.locator('.nav [data-page='+key+']').click()
   p.wait_for_function('(key)=>document.getElementById(key).classList.contains("active")',arg=key)
   p.wait_for_function('apiPending===0')
   assert p.evaluate('document.documentElement.scrollWidth')<=w+1,(w,key,p.evaluate('document.documentElement.scrollWidth'))
  assert p.locator('.nav button:visible').count()==(4 if w<=760 else 7)
  assert p.locator('#cards .card').count()==3
  for key in ['calculator','manual','archive','events','history','settings','dashboard']:nav(key)
  nav('settings');p.locator('.settings-search').fill('калибровка напряжения');assert p.locator('.setting-row').filter(has_text='Аккумулятор').count()==1;p.locator('.settings-search').fill('');
  for i in range(18):
   p.evaluate('(i)=>showSetting(i)',i);p.wait_for_function('apiPending===0');assert p.evaluate('document.documentElement.scrollWidth')<=w+1,(w,i,p.evaluate('document.documentElement.scrollWidth'))
  p.evaluate('showSetting(-1)');p.locator('.settings-search').fill('аккумулятор');pin=p.locator('.setting-pin29').filter(has_text='Аккумулятор').locator('.setting-favorite');pin.first.click();assert pin.first.get_attribute('aria-pressed')=='true';p.locator('.settings-search').fill('');assert p.locator('.settings-flat h3').filter(has_text='Избранное').count()==1
  p.evaluate('showSetting(0)');p.wait_for_function('apiPending===0');
  for theme in range(8):
   p.locator('.theme-swatch').nth(theme).click();assert p.locator('html').get_attribute('data-theme')==str(theme);assert p.evaluate('document.documentElement.scrollWidth')<=w+1
  p.locator('#personalSave').click();p.wait_for_function("!personalDirty&&personal118.theme==='7'");assert p.locator('html').get_attribute('data-theme')=='7'
  p.evaluate('showSetting(1)');p.wait_for_function('apiPending===0');order=p.evaluate('dashboardPrefs.order.slice()');rows=p.locator('#dashboardTileEditor .tile-editor-row');assert rows.count()==6;assert p.locator('#layoutPreview118>div').count()==6
  # Real mouse pointer drag; mobile touch devices use the same pointer handlers.
  grip=rows.nth(0).locator('.dp118-grip');grip.scroll_into_view_if_needed();target=rows.nth(1);target.scroll_into_view_if_needed();a=grip.bounding_box();z=target.bounding_box();p.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2);p.mouse.down();p.mouse.move(z['x']+z['width']/2,z['y']+z['height']/2,steps=6);p.mouse.up();assert p.evaluate('dashboardPrefs.order.slice()')==[order[1],order[0],*order[2:]],(w,p.evaluate('dashboardPrefs.order'))
  assert p.evaluate('dashboardDirty') and p.evaluate('typeof mockDashboard=== "undefined"');p.locator('#saveDashboardLayout').click();p.wait_for_function('!dashboardDirty&&typeof mockDashboard!=="undefined"');assert p.evaluate('mockDashboard.order')==[order[1],order[0],*order[2:]]
  nav('events');p.wait_for_function('eventCache.length===3');assert p.locator('#eventList .event').count()==3;assert p.locator('#eventFilter,#eventGroup118,#eventSearch283,#eventExportFiltered118,#eventsExport,#eventsCsv29').count()==0;assert p.locator('#eventsClear').is_visible();assert p.locator('#eventUtilities .utility-link').is_visible()
  nav('history');p.wait_for_function('historyCache.length===18');assert p.locator('#chartEvents118,#chartLoadEvents118,#chartMarks118,#exportCsv,#chartPng').count()==0;p.locator('#chartOptions121 summary').click();p.locator('#chartThreshold118').check();assert p.evaluate('historyPlot.max>=90');p.locator('#zoomIn').click();assert p.evaluate('chartZoom')==2;p.locator('#zoomReset').click()
  p.evaluate('openSetting271(17)');p.locator('#diagAdvanced120 > summary').click();p.locator('#diagRefresh119').click();p.wait_for_function('diagnosticsLoaded');assert 'Просадка питания' in p.locator('#smart118').inner_text();p.locator('#bootDetails118 summary').click();assert p.locator('#bootHistory118>div').count()==2
  p.locator('#diagExport').evaluate("e=>e.scrollIntoView({block:'center'})")
  with p.expect_download() as dl:p.locator('#diagExport').click()
  report=json.loads(dl.value.path().read_text());assert 'password' not in report and 'address' not in report['sensor1'] and report['sensor1']['temperature']==24
  nav('settings');p.evaluate('showSetting(9)');p.wait_for_function('!onlineRequest&&!apiPending');assert p.locator('.dp118-release,#otaStage118,#onlineDiag113').count()==0;assert p.locator('#onlineReleaseSelect').count()==0 and p.locator('#onlineInstall').is_disabled();assert p.locator('#onlineCheck').inner_text()=='Проверить обновления';assert p.locator('#onlineCheck').is_enabled();assert p.locator('#checkpointLoad,#otaRestoreLink').count()==0;assert not errs,(w,errs)
  print('PASS',w,'7 pages, 18 settings, 8 themes, search/favorites, drag/save, complete event list, simplified graph, SMART export and simple OTA',flush=True);p.close()
 b.close()
