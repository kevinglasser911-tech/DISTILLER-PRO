#!/usr/bin/env python3
"""Smart UI integration controls with simulated controller APIs; no secrets/network."""
from pathlib import Path
import re, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=r''';const base122=window.fetch;window.tg122={mode:3,preferredMode:3,botConfigured:true,botEnabled:false,mask:23,chat:'12345',relayHost:'relay.example.com',keySet:true,tokenSet:true,state:'ready',testState:'idle',utcQuarter:12};window.ha122={enabled:true,host:'192.168.1.10',port:1883,user:'mqtt',period:15,passwordSet:true,status:4};window.writes122=[];window.fetch=async (u,o={})=>{if(u==='/api/telegram'||u==='/api/ha'){const tg=u.endsWith('telegram');let d=tg?tg122:ha122;if(o.method==='POST'){let b=new URLSearchParams(o.body);writes122.push([u,Object.fromEntries(b)]);if(tg){d.mode=+b.get('mode');d.preferredMode=+b.get('preferredMode');d.botConfigured=b.get('bot')==='1';d.botEnabled=d.mode===1&&d.botConfigured;d.state=d.mode?'ready':'off';}else{d.enabled=b.get('enabled')==='1';d.status=d.enabled?4:0;}return new Response(JSON.stringify({ok:true}),{status:200});}return new Response(JSON.stringify(d),{status:200});}return base122(u,o);};'''
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    for w in (320,390,1280):
        p=browser.new_page(viewport={'width':w,'height':844});p.set_default_timeout(7000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
        p.wait_for_function("typeof tgUi==='function'&&typeof haPowerUi122==='function'")
        assert p.evaluate("[-46,-60,-75,-100,0].map(wifiQuality)")==['100%','80%','50%','0%','Нет Wi-Fi']
        p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(6)")
        p.wait_for_function('tgLoaded281&&!tgPolling')
        assert p.locator('#tgPower122').is_checked() and p.locator('#tgMode').input_value()=='3'
        p.locator('#tgPower122').uncheck();assert p.locator('#tgTest').is_disabled();p.locator('#tgSave').click();p.wait_for_function('!tgSaving&&!tgPolling&&tg122.mode===0')
        assert p.locator('#tgMode').input_value()=='3' and p.locator('#tgRelayHost').input_value()=='relay.example.com'
        assert p.evaluate('tg122.botConfigured&&tg122.keySet&&tg122.tokenSet')
        p.locator('#tgPower122').check();p.locator('#tgSave').click();p.wait_for_function('!tgSaving&&!tgPolling&&tg122.mode===3')
        p.evaluate('showSetting(13)');p.wait_for_function('haLoaded281');assert p.locator('#haEnabled').is_checked()
        p.locator('#haEnabled').uncheck();p.locator('#haSave').click();p.wait_for_function('!haDirty&&!ha122.enabled');assert p.locator('#haHost').input_value()=='192.168.1.10'
        p.locator('#haEnabled').check();p.locator('#haSave').click();p.wait_for_function('!haDirty&&ha122.enabled');assert p.evaluate('ha122.passwordSet')
        assert p.evaluate('writes122.length')==4
        assert p.evaluate('document.documentElement.scrollWidth')<=w+1
        assert not errors,errors
        print('PASS',w,'RSSI percentages, Telegram power off/on with saved mode and bot settings, HA power off/on, layout',flush=True)
        p.close()
    browser.close()
