#!/usr/bin/env python3
"""Browser regression for actual Wi-Fi handoff UI, simulated API."""
from pathlib import Path
import re,os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=''';const baseWifi120=window.fetch;let wifi120={ap:true,apIp:'192.168.4.1',staConfigured:false,staConnected:false,staIp:'0.0.0.0',clientViaAp:true,trial:false,result:'idle'};window.fetch=async(u,o={})=>{if(u==='/api/wifi')return new Response(JSON.stringify(wifi120));if(u==='/api/wifi/connect'){wifi120={...wifi120,trial:true,result:'connecting',target:'Home',trialAttempt:1,trialMaxAttempts:3};return new Response('{"ok":true}');}return baseWifi120(u,o);};'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function("document.getElementById('wifiMainIp').textContent==='192.168.4.1'");p.evaluate('clearInterval(updateTimer)')
  assert p.locator('#wifiIpPopup').is_hidden()
  p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(2)");p.wait_for_function('!wifiFetchInFlight&&!wifiOverviewInFlight');p.locator('#wifiSsid').fill('Home');p.locator('#wifiPassword').fill('password123');p.locator('#saveWifi').click();p.wait_for_function('wifiWaiting&&!wifiFetchInFlight');assert p.locator('#wifiIpPopup').is_hidden()
  p.evaluate("wifi120={...wifi120,trialAttempt:2,staConnected:true,staIp:'192.168.1.40'};wifiState()");p.wait_for_function('!wifiFetchInFlight');assert 'Повторная попытка 2 из 3' in p.locator('#wifiNotice').inner_text();assert p.locator('#wifiIpPopup').is_hidden()
  p.evaluate("wifi120={...wifi120,trial:false,result:'success',staConfigured:true,ssid:'Home'};wifiState()");p.wait_for_function("!wifiWaiting&&!wifiFetchInFlight");assert p.locator('#wifiIpPopup').is_visible();assert p.locator('#wifiPopupAddress').inner_text()=='192.168.1.40';assert p.locator('#wifiPopupOpen').get_attribute('href')=='http://192.168.1.40/'
  p.locator('#wifiPopupClose').click();p.evaluate('wifiState()');p.wait_for_function('!wifiFetchInFlight');assert p.locator('#wifiIpPopup').is_hidden()
  p.evaluate("document.querySelector('.nav [data-page=dashboard]').click()");assert p.locator('#netShort').inner_text()=='192.168.1.40';p.locator('#netFold > summary').click();assert p.locator('#wifiMainIp').inner_text()=='192.168.1.40';assert p.locator('#wifiMainAddress').is_visible()
  p.evaluate("wifi120.staIp='192.168.1.41';wifiState()");p.wait_for_function('!wifiFetchInFlight');assert p.locator('#wifiIpPopup').is_visible();assert p.locator('#wifiPopupAddress').inner_text()=='192.168.1.41';assert p.evaluate('document.documentElement.scrollWidth')<=w+1
  p.evaluate("wifi120.staConnected=false;wifiState()");p.wait_for_function('!wifiFetchInFlight');assert p.locator('#wifiMainIp').inner_text()=='192.168.4.1';assert 'недоступна' in p.locator('#wifiPopupHint').inner_text();assert not errors,errors;p.close()
 b.close()
print('PASS: Wi-Fi setup, retry progress, IP handoff, no duplicate popup, DHCP change, fallback and 320/390/1280px')
