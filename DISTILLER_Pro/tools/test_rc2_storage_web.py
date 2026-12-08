#!/usr/bin/env python3
"""Storage error messages on the actual WEB UI, with mock responses only."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re, os
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+=''';const storageFetch=window.fetch;window.fetch=async(u,o={})=>{if(u==='/api/personalization'){if(o.method==='POST')return new Response(JSON.stringify({ok:false,error:'NVS theme: ESP_ERR_NVS_NOT_ENOUGH_SPACE; NVS free=0/504'}),{status:500});return new Response(JSON.stringify({title:'DISTILLER PRO',subtitle:'Stable',build:'',version:'',theme:0}));}if(u==='/api/wifi')return new Response(JSON.stringify({ap:true,staConnected:true,staIp:'192.168.1.10',ssid:'test',result:'storage_failed',storageError:'EEPROM.commit: ESP_FAIL; rollback=FAILED'}));return storageFetch(u,o);};'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for w in [390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(10000);p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function("fresh283() && apiPending===0");p.evaluate('clearInterval(updateTimer)');p.locator('.nav [data-page=settings]').click();p.evaluate('showSetting(0)');p.locator('.theme-swatch').nth(3).click();p.locator('#personalSave').click();p.wait_for_function("document.getElementById('personalNotice').textContent.includes('ESP_ERR_NVS_NOT_ENOUGH_SPACE')");assert p.evaluate('personalDirty');p.evaluate('wifiWaiting=true;wifiState()');p.wait_for_function("document.getElementById('wifiNotice').textContent.includes('rollback=FAILED')");assert 'Прежняя сеть сохранена' not in p.locator('#wifiNotice').text_content();print('PASS',w,'NVS error visible, dirty theme retained, Wi-Fi rollback failure reported',flush=True);p.close()
 b.close()
