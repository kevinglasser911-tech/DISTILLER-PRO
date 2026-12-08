#!/usr/bin/env python3
"""Mock browser regression for acknowledgement: same event silent, new event re-arms."""
from pathlib import Path
import re, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    for w in [320,390,1280]:
        p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(6000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
        p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283()&&apiPending===0');p.evaluate('clearInterval(updateTimer)')
        def apply(js):p.evaluate(js+';render(status283);syncBrowserAlarm(status283)')
        btn=p.locator('#alarmAck285');banner=p.locator('#alarmBanner');assert not banner.is_visible()
        apply("Object.assign(status283.sensors[0],{state:'НЕТ СВЯЗИ',found:false,readOk:false,temperature:null})")
        assert btn.is_visible() and btn.is_enabled() and 'НЕТ СВЯЗИ' in banner.inner_text()
        btn.click();assert btn.is_disabled() and banner.is_visible() and 'acknowledged120' in banner.get_attribute('class')
        apply('status283.uptime++');assert btn.is_disabled() and banner.is_visible()
        apply("Object.assign(status283.sensors[1],{state:'НЕТ СВЯЗИ',found:false,readOk:false,temperature:null})")
        assert btn.is_enabled();btn.click();assert btn.is_disabled()
        apply("for(const s of status283.sensors)Object.assign(s,{state:'НОРМА',found:true,readOk:true,temperature:24})")
        assert not banner.is_visible() and not btn.is_visible()
        apply("Object.assign(status283.sensors[0],{state:'АВАРИЯ',temperature:95})")
        assert btn.is_enabled() and banner.is_visible() and 'АВАРИЯ' in banner.inner_text();btn.click();assert p.evaluate("getComputedStyle(document.getElementById('alarmBanner')).animationName")=="none"
        assert p.evaluate('document.documentElement.scrollWidth')<=w+1
        p.evaluate('setTelemetryStale(true)');assert not btn.is_visible();assert not errs,errs
        p.close();print('PASS',w,'acknowledge, persistent banner, same alarm, new alarm, recovery, stale telemetry',flush=True)
    b.close()
