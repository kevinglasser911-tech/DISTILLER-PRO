#!/usr/bin/env python3
"""Browser regressions: temporary integration errors, unsaved TFT draft and revision conflict."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+='''
const base123=window.fetch;let failHa123=true,failTg123=true,displayConflict123=false,displayDelay123=false,displayPosts123=[];
let display123={ok:true,revision:10,theme:0,accent:0,layout:0,brightness:0,autoDim:0,sleepCode:0,returnCode:0,font:0,showIp:1,showWifi:1,showBattery:1,showTimer:1,blinkAlarm:1,animations:1,displaySensors:3,displayPrimaryChannel:0,nightEnabled:0,nightStart:22,nightEnd:7,nightOffset:0};
let tg123={mode:1,mask:23,chat:'123',tokenSet:true,keySet:false,state:'ready',testState:'idle',queued:0,sent:0,failed:0,dropped:0,maxMs:0,freeHeap:90000,largestBlock:40000,minHeap:65000,minBlock:28000};
const reply123=(j,status=200)=>new Response(JSON.stringify(j),{status});
window.fetch=async (u,o={})=>{if(u==='/api/ha/local/config'&&o.method!=='POST'&&failHa123)return reply123({},503);if(u==='/api/telegram')return failTg123?reply123({},503):reply123(tg123);if(u==='/api/display'){if(o.method==='POST'){let b=Object.fromEntries(new URLSearchParams(o.body));displayPosts123.push(b);if(displayConflict123)return reply123({ok:false,error:'Настройки изменились'},409);for(const k in b)display123[k]=Number(b[k]);display123.revision++;return reply123(display123);}let snap={...display123};if(displayDelay123)await new Promise(r=>setTimeout(r,450));return reply123(snap);}return base123(u,o);};
'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
 for w in (390,1280):
  p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283() && apiPending===0');p.evaluate('clearInterval(updateTimer)')
  p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(13)")
  p.wait_for_function("!apiPending && $('haNotice').textContent.includes('Нет связи')")
  assert p.locator('#haRotate30').is_disabled()
  p.evaluate('failHa123=false;haRefresh()');p.wait_for_function("!haBusy30 && $('haNotice').textContent==='Выключено'")
  p.on('dialog',lambda d:d.accept())
  p.locator('#haEnabled').check();p.wait_for_function('haPosts===1&&!haBusy30')
  assert p.locator('#haRotate30').is_enabled() and p.locator('#haKey30').input_value()=='demo-local-key'
  p.evaluate('showSetting(6)');p.wait_for_function("!tgPolling && $('tgTestResult').textContent.includes('Не удалось')");assert p.locator('#tgMode').is_disabled();p.evaluate('failTg123=false;tgRefresh(false)');p.wait_for_function('tgLoaded281&&!tgPolling');assert p.locator('#tgMode').is_enabled();assert p.locator('#tgTest').is_enabled()
  p.evaluate('showSetting(12)');p.wait_for_function('displayPrefsRevision===10&&!apiPending');p.evaluate('displayDelay123=true;loadDisplayPreferences()');p.locator('#dp_theme').evaluate("el=>{el.value='2';el.dispatchEvent(new Event('input',{bubbles:true}))}");p.wait_for_function('!apiPending');assert p.locator('#dp_theme').input_value()=='2';assert p.evaluate('displayPrefsDirty')
  p.evaluate("displayConflict123=true;document.getElementById('displayPrefsForm').requestSubmit()");p.wait_for_function('displayPosts123.length===1&&!displayPrefsBusy');assert 'изменены на устройстве' in p.locator('#displayPrefsNotice').inner_text();assert p.evaluate('displayPrefsDirty');p.evaluate('displayConflict123=false;displayDelay123=false;display123.revision=11;display123.theme=1');p.locator('#reloadDisplayPrefs').evaluate('el=>el.click()');p.wait_for_function('displayPrefsRevision===11&&!displayPrefsDirty');assert p.locator('#dp_theme').input_value()=='1';assert p.evaluate('tftNightPreview125(Date.UTC(2026,0,1,23)/1000,1,22,7,0) && !tftNightPreview125(Date.UTC(2026,0,1,12)/1000,1,22,7,0) && !tftNightPreview125(null,1,22,7,0) && tftNightPreview125(Date.UTC(2026,0,1,21)/1000,1,22,7,4)');p.evaluate("window.tftStatus={...window.tftStatus,clockEpoch:Date.UTC(2026,0,1,23)/1000,sensors:[{channel:1,monitored:true,found:false,readOk:false,temperature:null,lastTemperature:25.5,stale:true,state:'НЕТ СВЯЗИ',name:'Куб'}]};$('dp_nightEnabled').value='1';$('dp_nightStart').value='22';$('dp_nightEnd').value='7';$('dp_nightOffset').value='0';$('tftModel113').value='0';renderTftPreview()");assert '~25.5' in p.locator('#tftPreview').text_content();p.evaluate("$('tftModel113').value='1';renderTftPreview()");assert '~25.5' in p.locator('#tftPreview').text_content();assert not errors,errors;print('PASS',w,'Local HA and Telegram load recovery; TFT draft, revision conflict, reload',flush=True);p.close()
 b.close()
