#!/usr/bin/env python3
"""Exercise the browser OTA catalog using only simulated HTTP responses."""
from pathlib import Path
import os,re
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
exec((root/'tools/test_stable_ota.py').read_text().split('with sync_playwright() as pw:',1)[0])
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for width in [320,390,1280]:
  p=b.new_page(viewport={'width':width,'height':844})
  errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
  p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
  p.wait_for_function('fresh283() && apiPending===0')
  p.evaluate("document.querySelector('.nav [data-page=settings]').click(); showSetting(9)")
  p.wait_for_function('onlineCapacity131>0&&!apiPending')
  def dashboard():
   p.evaluate("document.querySelector('.nav [data-page=dashboard]').click()")
  notice=p.locator('#otaDashboardNotice')
  assert p.evaluate("manifestCalls===0") and notice.is_hidden()
  p.evaluate("()=> $('onlineCheck').onclick()")
  dashboard()
  assert notice.is_visible() and 'V1.1.34-C3' in notice.inner_text()
  notice.click()
  assert p.evaluate('activeSetting===9') and p.locator('#onlineInstall').is_enabled()
  p.evaluate("manualOta125.capacity=1000000;onlineRefresh30()")
  p.wait_for_function("!apiPending&&$('otaDashboardNotice').hidden")
  p.evaluate("manualOta125.capacity=1966080;manualOta125.version='V1.1.34-C3';onlineRefresh30()")
  p.wait_for_function("!apiPending&&$('onlineInstalled').textContent==='V1.1.34-C3'")
  dashboard()
  assert notice.is_hidden()
  p.evaluate("offline=true;$('onlineCheck').onclick()")
  assert p.evaluate("!onlineManifest131&&!unexpectedWrites&&!manualUploads125")
  assert p.evaluate('document.documentElement.scrollWidth')<=width+1 and not errors,errors
  p.close()
  print('PASS: OTA dashboard, fresh manifest, current version, size limit, offline',width)
 b.close()
