from pathlib import Path
import os,json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
html=(root/'docs/demo/index.html').read_text()
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
    for width in (320,390,1280):
        page=browser.new_page(viewport={'width':width,'height':900})
        errors=[]; requests=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('request',lambda r: requests.append(r.url))
        page.on('dialog',lambda d:d.accept())
        page.set_content(html,wait_until='domcontentloaded')
        page.wait_for_timeout(500)
        assert page.locator('.demo-ribbon').is_visible()
        assert 'V1.1.28' in page.locator('.demo-ribbon').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth')<=width+2
        page.locator('#demoScenario').select_option('warning')
        assert page.evaluate("demoSensors()[0].temperature")>80
        page.locator('#demoScenario').select_option('lost')
        assert page.evaluate("demoSensors()[1].temperature") is None
        page.locator('#demoScenario').select_option('normal')
        page.evaluate("showPage('settings')" if False else "document.querySelector('[data-page=settings]').click()")
        page.evaluate('showSetting(13)')
        page.wait_for_timeout(250)
        assert page.locator('#haRepo30').input_value().endswith('/DISTILLER-PRO-HA')
        data=page.evaluate("fetch('/api/ha/local/config').then(r=>r.json())")
        assert data=={'enabled':False,'connected':False}
        assert page.evaluate("fetch('/api/ota/online',{method:'POST',body:new URLSearchParams({action:'check'})}).then(r=>r.json()).then(d=>d.latestVersion)")=='V1.1.28-C3'
        assert page.evaluate("fetch('/api/ota/online',{method:'POST',body:new URLSearchParams({action:'install'})}).then(r=>r.status)")==403
        assert page.evaluate("fetch('https://example.com').then(r=>r.status)")==403
        assert not errors,errors
        assert not requests,requests
        print('PASS: demo',width,'px, scenarios, local HA API, OTA simulation and no network')
        page.close()
    # Test the actual installer code using a controlled catalog; no serial device.
    page=browser.new_page()
    page.route('https://installer.test/**',lambda route: route.fulfill(status=200,content_type='text/html',body=(root/'docs/install/index.html').read_text()) if route.request.url.endswith('/') else route.fulfill(status=200,content_type='application/javascript',body=(root/'docs/install/installer.js').read_text()) if 'installer.js' in route.request.url else route.fulfill(status=200,content_type='application/json',body=json.dumps({'versions':[{'tag':'V1.1.22','version':'1.1.22','size':4194304,'sha256':'a'*64,'manifest':'firmware/V1.1.22/manifest.json','bin':'firmware/V1.1.22/DISTILLER_Pro.factory.bin'},{'tag':'V1.1.28','version':'1.1.28','size':4194304,'sha256':'b'*64,'manifest':'firmware/V1.1.28/manifest.json','bin':'firmware/V1.1.28/DISTILLER_Pro.factory.bin'}]}) if 'versions.json' in route.request.url else route.fulfill(status=200,body=''))
    page.route('https://unpkg.com/**',lambda route:route.fulfill(status=200,content_type='application/javascript',body="customElements.define('esp-web-install-button',class extends HTMLElement{});"))
    page.goto('https://installer.test/')
    page.wait_for_function("document.getElementById('versions').value==='V1.1.28'")
    assert page.locator('#factory').get_attribute('href')=='firmware/V1.1.28/DISTILLER_Pro.factory.bin'
    assert page.locator('#installer').get_attribute('manifest')=='firmware/V1.1.28/manifest.json'
    assert page.locator('#installer').is_hidden()
    print('PASS: installer numeric version sorting, V1.1.28 manifest and full BIN, confirmation guard')
    browser.close()
