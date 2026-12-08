#!/usr/bin/env python3
"""Mock browser: fixed history and OTA scheduler suspension/resume."""
from pathlib import Path
import re,os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+=''';const baseFetch121=window.fetch;window.calls121=[];window.fetch=async (url,options={})=>{calls121.push(url);return baseFetch121(url,options)};'''
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    for w in [320,390,1280]:
        p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(6000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
        p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283()&&apiPending===0');p.evaluate('clearInterval(updateTimer)')
        assert p.locator('#historyPeriod option').count()==1 and p.locator('#historyPeriod').input_value()=='60'
        assert p.locator('#batGraph,#batEstimate29,#batHour,#batDay').count()==0
        p.evaluate("document.querySelector('.nav [data-page=history]').click()")
        p.wait_for_function('!apiPending&&!historyLoading');assert not p.locator('#historyPeriod').is_visible()
        assert p.evaluate("calls121.includes('/api/history?minutes=60')")
        # Exercise the actual scheduler using deterministic jobs (no network).
        state=p.evaluate('''()=>{let calls=[];pollJobs118.clear();pollCursor118=0;for(const name of ['status','ota-active','network','history','events','telegram','archive','settings','ota-dashboard']){pollRegister118(name,1,()=>true,()=>calls.push(name));}onlineData={busy:true};for(let i=0;i<12;i++){for(const j of pollJobs118.values())j.due=0;pollTick118()}let busy=calls.slice();calls=[];onlineData={busy:false};window.tftStatus.otaRamActive=false;for(let i=0;i<18;i++){for(const j of pollJobs118.values())j.due=0;pollTick118()}return {busy,resumed:calls}}''')
        assert set(state['busy'])=={'status','ota-active'},state
        assert {'network','history','events','telegram','archive','settings'}<=set(state['resumed']),state
        p.evaluate("onlineRender30({busy:true,state:'checking',phase:3,installed:'V1.1.21-C3',releases:[],message:'Подготовка'})")
        assert not p.locator('#onlineCancel121').evaluate('e=>e.hidden')
        p.evaluate("onlineRender30({busy:true,state:'downloading',phase:2,installed:'V1.1.21-C3',version:'V1.1.22-C3',releases:[],bytes:10,total:100})")
        assert p.locator('#onlineCancel121').evaluate('e=>e.hidden')
        assert p.evaluate('document.documentElement.scrollWidth')<=w+1
        assert not errs,errs
        p.close();print('PASS',w,'one-hour graph, no battery plots, OTA-only polling, resume, cancel gating',flush=True)
    b.close()
