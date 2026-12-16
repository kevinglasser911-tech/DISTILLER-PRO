#!/usr/bin/env python3
"""Chromium with device API mocks; verifies new backup flow and sound activation."""
from pathlib import Path
import re, json, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text();mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock=mock.replace('let d;if(u.includes', '''let d;if(u==='/api/backup/full')return new Response('1234abcd');else if(u==='/api/backup/extra')return new Response('abcdef12');else if(u==='/api/backup/checkpoint'){const full=window.checkpointFull;d={ok:true,full117:full,...(new URLSearchParams(o.body).get('confirm')==='EXPORT_PRIVATE'?{device:'1234abcd',appearance:'',...(full?{extra:'abcdef12'}:{})}:{})};}else if(u==='/api/backup/restore'){const p=Object.fromEntries(new URLSearchParams(o.body));window.restorePosts.push(p);d={ok:true,all:true,telegram:true,mqtt:true,differentDevice:false,telegramMode:1,mqttEnabled:true};}else if(u.includes''',1)
mock+=''';window.restorePosts=[];window.checkpointFull=true;Object.defineProperty(window,'localStorage',{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})()});'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
 for w in [390,1280]:
  p=b.new_page(viewport={'width':w,'height':844},has_touch=w==390,is_mobile=w==390,accept_downloads=True);p.set_default_timeout(6000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function("typeof saveFullBackup==='function'");
  with p.expect_download(timeout=6000) as dl:p.evaluate('saveFullBackup()')
  data=json.loads(dl.value.path().read_text());assert data['schema']=='full255' and data['device']=='1234abcd' and data['extra']=='abcdef12' and data['firmwareVersion']==re.search(r'DISTILLER_FIRMWARE_VERSION "([^"]+)"',(root/'DISTILLER_Pro.ino').read_text()).group(1)
  p.evaluate('(d)=>stageBackup281(d,"test")',data);assert p.evaluate('restorePosts.at(-1).extra')=='abcdef12'
  old={k:v for k,v in data.items() if k!='extra'};p.evaluate('(d)=>stageBackup281(d,"old")',old);assert p.evaluate('!Object.hasOwn(restorePosts.at(-1),"extra")')
  # Real click in browser, not a synthetic dispatch or direct call to play().
  p.evaluate("let t=document.createElement('button');t.id='soundTest116';t.textContent='sound';t.style.cssText='position:fixed;top:0;left:0;z-index:999999';t.onclick=()=>testTone('alarm');document.body.append(t)")
  p.locator('#soundTest116').click();p.wait_for_function("testFeedback.includes('Воспроизводится')||testFeedback.includes('завершён')",timeout=5500);assert not errs,errs
  print('PASS',w,'full backup extension, manual backup, actual browser sound startup',flush=True);p.close()
 b.close()
