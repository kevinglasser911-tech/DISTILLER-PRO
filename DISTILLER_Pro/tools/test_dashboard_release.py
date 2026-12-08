#!/usr/bin/env python3
"""Browser tests for online OTA; no real Flash or GitHub traffic."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+='''
const oldFetch30=window.fetch;let mockOnline={installed:'V1.0.3-C3',state:'idle',version:'',message:'Не проверено',notes:'',available:false,busy:false,auto:true,bytes:0,total:0,bootId:123},onlinePosts=[];
window.fetch=async (url,options={})=>{if(url.split('?')[0]==='/api/ota/online'){if(options.method==='POST'){let p=new URLSearchParams(options.body),a=p.get('action');onlinePosts.push(a);if(a==='check'){mockOnline={...mockOnline,state:'checking',busy:true,message:'Проверка GitHub…'};}else if(a==='prefs'){mockOnline.auto=p.get('auto')==='1';if(p.has('notify'))throw Error('unexpected notify');}else if(a==='install'){if(p.get('version')!=='V1.1-C3')throw Error('wrong version');mockOnline={...mockOnline,state:'downloading',busy:true,message:'Загрузка',bytes:600,total:1000};}}return new Response(JSON.stringify(mockOnline),{status:200,headers:{'Content-Type':'application/json'}});}return oldFetch30(url,options);};
'''
# Dashboard-specific regression: only GET, direct navigation, no stale banner.
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
    for w in [320,390,1280]:
        page=browser.new_page(viewport={'width':w,'height':844},has_touch=w<=390,is_mobile=w<=390)
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept())
        page.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
        page.wait_for_function('fresh283() && apiPending===0');page.evaluate('clearInterval(updateTimer)')
        n=page.locator('#otaDashboardNotice')
        assert not n.is_visible()
        page.evaluate("mockOnline={...mockOnline,state:'available',version:'V1.0.4-C3',available:true,busy:false,releases:[{tag:'v1.0.4',version:'V1.0.4-C3',order:1,fits:true,shaAvailable:true,size:100000}]};onlineRefresh30()")
        n.wait_for(state='visible');assert 'V1.0.4-C3' in n.inner_text()
        r=n.bounding_box();assert r['x']>=0 and r['x']+r['width']<=w+1 and r['y']+r['height']<=844
        if w<=390:assert r['y']+r['height']<=page.locator('.sidebar').bounding_box()['y']
        assert page.evaluate('document.documentElement.scrollWidth')<=w+1
        assert page.evaluate('onlinePosts.length')==0
        n.click();page.wait_for_function("activeSetting===9 && !onlineRequest && document.getElementById('settings').classList.contains('active')")
        assert page.locator('#onlineOtaPanel').is_visible() and page.locator('#onlineInstall').is_enabled()
        assert not n.is_visible() and page.evaluate('onlinePosts.length')==0
        page.locator('.nav [data-page=dashboard]').click();n.wait_for(state='visible')
        page.evaluate("mockOnline={...mockOnline,state:'current',version:'V1.0.3-C3',available:false};onlineRefresh30()")
        n.wait_for(state='hidden')
        page.evaluate("mockOnline={...mockOnline,state:'available',version:'V1.0.4-C3',available:true};onlineRefresh30()")
        n.wait_for(state='visible')
        page.evaluate("mockOnline={...mockOnline,state:'checking',busy:true};onlineRefresh30()")
        n.wait_for(state='hidden')
        page.evaluate("mockOnline={...mockOnline,state:'available',busy:false};onlineRefresh30()")
        n.wait_for(state='visible')
        page.evaluate("onlineApi30=async()=>{throw Error('offline')};onlineRefresh30()")
        n.wait_for(state='hidden');assert page.evaluate('onlinePosts.length')==0
        assert not errors,errors
        print('PASS dashboard release notice:',w,'version, no POST, direct OTA, current, busy, offline, mobile navigation',flush=True)
        page.close()
    browser.close()
