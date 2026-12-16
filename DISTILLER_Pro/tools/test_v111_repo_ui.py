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
  assert p.locator('#onlineRepoEdit,#onlineRepoInput,#onlineRepoReset').count()==0
  p.evaluate("()=> $('onlineCheck').onclick()")
  assert p.locator('#onlineFullNotes').get_attribute('href')=='https://github.com/kevinglasser911-tech/DISTILLER-PRO/releases/tag/V1.1.34'
  for file in ['../bad.bin','https://example.invalid/firmware.bin','DISTILLER-PRO-V1.1.32-C3.bin']:
   p.evaluate("async file=>{remote.file=file;await $('onlineCheck').onclick()}",file)
   assert p.locator('#onlineInstall').is_disabled()
   assert p.evaluate("!onlineManifest131&&!unexpectedWrites&&!manualUploads125")
  assert p.evaluate('document.documentElement.scrollWidth')<=width+1 and not errors,errors
  print('PASS: official OTA origin, release notes, mismatched and external files rejected',width)
  p.close()
 b.close()
