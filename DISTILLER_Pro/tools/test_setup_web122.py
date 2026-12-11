#!/usr/bin/env python3
"""Mock browser regression for uncompressed first-run web page and route wiring."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,os,re
root=Path(__file__).resolve().parents[1]
html=(root/'setup_web122.h').read_text().split('R"SETUP(',1)[1].split(')SETUP"',1)[0]
s=(root/'DISTILLER_Pro.ino').read_text()
assert 'if(!wifiStaConfigured || (wifiAPEnabled && !homeWifiConnectedNow())) {sendSetup122();return;}' in s
assert 'webServer.on("/setup", HTTP_GET' in s and 'webServer.on("/panel", HTTP_GET' in s
assert 'if(!acceptsGzip122()){sendSetup122();return;}' in s and '406 Not Acceptable' not in s
assert 'webServer.send_P(200,PSTR("text/html; charset=utf-8"),SETUP_WEB122)' in s
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    for width in (320,390,1280):
        p=browser.new_page(viewport={'width':width,'height':844});p.set_default_timeout(12000)
        errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        mock="""let state122={firmwareVersion:'V1.1.29-C3',staConfigured:false,staConnected:false,staIp:'0.0.0.0',trial:false,result:'idle'},posts122=[];window.fetch=async (u,o={})=>{let j;if(u==='/api/wifi')j=state122;else if(u.startsWith('/api/wifi/scan'))j={scanning:false,networks:[{ssid:'Home test'}]};else if(u==='/api/wifi/connect'){if(o.headers['X-Requested-With']!=='MoonshineMonitor')throw Error('Missing header');posts122.push(o.body.toString());Object.assign(state122,{trial:true,result:'connecting'});j={ok:true,saved:false};}else throw Error(u);return new Response(JSON.stringify(j),{status:200});};"""
        p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function("document.getElementById('notice').textContent.includes('Готов')")
        assert p.evaluate('document.documentElement.scrollWidth')<=width
        assert p.locator('#buildVersion').inner_text()=='DISTILLER PRO · V1.1.29-C3'
        p.locator('#scan').click();p.locator('#networks').select_option('Home test');assert p.locator('#ssid').input_value()=='Home test'
        p.locator('#password').fill('badpass123');p.locator('#connect').click();p.wait_for_function('seenTrial===true');assert p.evaluate("posts122.length")==1
        p.evaluate("Object.assign(state122,{trial:false,result:'failed'})");p.wait_for_function("document.getElementById('notice').textContent.includes('Не удалось подключиться')");assert p.locator('#connect').is_enabled()
        p.evaluate("Object.assign(state122,{trial:false,result:'storage_failed',storageError:'readback: ESP_ERR_NVS_NOT_FOUND'})");p.wait_for_function("document.getElementById('notice').textContent.includes('ESP_ERR_NVS_NOT_FOUND')")
        p.locator('#password').fill('correctpass');p.locator('#connect').click();p.wait_for_function('seenTrial===true');assert p.evaluate("posts122.length")==2
        p.evaluate("Object.assign(state122,{trial:false,result:'success',staConfigured:true,staConnected:true,staIp:'192.168.1.50'})");p.locator('#result').wait_for(state='visible');assert p.locator('#ip').inner_text()=='192.168.1.50';assert p.locator('#openHome').get_attribute('href')=='http://192.168.1.50/';assert p.locator('a[href="/panel"]').is_visible();assert 'Домашняя сеть подключена' in p.locator('#notice').inner_text()
        p.evaluate("Object.assign(state122,{settingsPending:true})");p.wait_for_function("document.getElementById('notice').textContent.includes('Wi-Fi сохранён отдельно')")
        assert not errors,errors;p.close()
    browser.close()
print('PASS: independent plain HTML, route fallback, scan, failed attempt, retry, saved IP and 320/390/1280px (mock API)')
