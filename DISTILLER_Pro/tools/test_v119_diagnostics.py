#!/usr/bin/env python3
"""Browser checks for conservative diagnostics. All data are mock snapshots."""
from pathlib import Path
import re, json, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+=''';const base119=window.fetch;let calls119=0;let snap119={uptime:100,heap:53228,heapTotal:250000,sketchSize:1901376,appCapacity119:1966080,sketchFree:1966080,staConnected:true,wifiRssi:-48,sensor1:{monitored:true,installed:true,found:true,readOk:true,uiState:1,totalErrors:188,address:'A'},sensor2:{monitored:true,installed:true,found:true,readOk:true,uiState:1,totalErrors:189,address:'B'},sensor3:{monitored:false,totalErrors:0,address:'C'}};window.fetch=async(u,o={})=>{if(u==='/api/diagnostics'){calls119++;return new Response(JSON.stringify(snap119));}return base119(u,o);};'''
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    p=b.new_page(viewport={'width':390,'height':844},accept_downloads=True);errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
    p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
    p.wait_for_function('fresh283()&&apiPending===0');p.evaluate('clearInterval(updateTimer)')
    assert p.evaluate("!pollJobs118.has('diagnostics')&&!pollJobs118.has('storage')")
    p.evaluate('openSetting271(17)');assert p.locator('#deviceSummary120').is_visible();assert p.evaluate('calls119')==0;assert p.locator('#diagAdvanced120').get_attribute('open') is None;p.locator('#diagAdvanced120 > summary').click();assert p.evaluate('calls119')==0;p.locator('#diagRefresh119').click();p.wait_for_function('diagnosticsLoaded&&!diagnosticsLoading')
    assert p.evaluate('calls119')==1
    p.locator('#diagDetails summary').click()
    def val(name):return p.locator('#diagGrid .diag-item').filter(has=p.locator('small',has_text=re.compile('^'+re.escape(name)+'$'))).locator('strong').inner_text()
    assert val('Заполнение раздела')=='96.7%';assert val('Запас в разделе приложения')=='64704 байт';assert val('Ошибок с прошлого обновления 1')=='—'
    p.evaluate('snap119.uptime+=30;snap119.sensor1.totalErrors+=2')
    p.locator('#diagRefresh119').click();p.wait_for_function('calls119===2&&!diagnosticsLoading');assert val('Ошибок с прошлого обновления 1')=='2'
    assert p.evaluate("!pollJobs118.has('diagnostics')")
    p.evaluate('snap119.uptime=1;snap119.sensor1.totalErrors=0;delete snap119.appCapacity119')
    p.locator('#diagRefresh119').click();p.wait_for_function('calls119===3&&!diagnosticsLoading');assert val('Ошибок с прошлого обновления 1')=='—';assert val('Заполнение раздела')=='—'
    p.evaluate('snap119.appCapacity119=1966080')
    p.locator('#diagExport').evaluate("e=>e.scrollIntoView({block:'center'})")
    with p.expect_download() as dl:p.locator('#diagExport').click()
    report=json.loads(dl.value.path().read_text());assert report['appCapacity119']==1966080 and report['sketchSize']==1901376 and 'address' not in report['sensor1']
    assert not errs,errs
    b.close()
print('PASS: on-demand only, manual refresh, app capacity, sensor deltas/reset, legacy response, sanitized export')
