#!/usr/bin/env python3
"""Repeated passive reads share a request without sharing results across writes (mock HTTP)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+='''
const base125=window.fetch;let queueCalls125=[],track125=false,revision125=1;
window.fetch=async (u,o={})=>{if(track125&&u==='/api/display/hardware'){const method=o.method||'GET';queueCalls125.push(method);await new Promise(r=>setTimeout(r,40));if(method==='POST')revision125++;return new Response(JSON.stringify({ok:true,revision:revision125}),{status:200});}return base125(u,o);};
'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox']);p=b.new_page();p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283() && apiPending===0');p.evaluate('clearInterval(updateTimer)');p.evaluate('track125=true')
 results=p.evaluate('''async()=>{let values=await Promise.all(Array.from({length:50},()=>apiFetch('/api/display/hardware').then(r=>r.json())));return {values,calls:queueCalls125.slice(),pending:apiPending}}''');assert results['calls']==['GET'] and len(results['values'])==50 and all(x['revision']==1 for x in results['values'])
 results=p.evaluate('''async()=>{queueCalls125=[];const first=apiFetch('/api/display/hardware').then(r=>r.json());const write=apiFetch('/api/display/hardware',{method:'POST',body:new URLSearchParams({model:'1'})}).then(r=>r.json());const after=apiFetch('/api/display/hardware').then(r=>r.json());const values=await Promise.all([first,write,after]);return {values,calls:queueCalls125.slice(),pending:apiPending}}''');assert results['calls']==['GET','POST','GET'] and [x['revision'] for x in results['values']]==[1,2,2];assert p.evaluate('apiPending===0&&sharedReads.size===0&&!apiRunning');print('PASS: 50 parallel reads → 1 mock HTTP request; GET/POST/GET isolation; empty queue',flush=True);b.close()
