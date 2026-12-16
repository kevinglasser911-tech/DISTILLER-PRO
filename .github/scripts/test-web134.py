"""Regression cases for transient sensor errors, stale charts and dashboard preferences."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

root=Path(__file__).resolve().parents[2]
html=(root/'docs/demo/index.html').read_text()
# Only intercept the history request. All other paths use the project's offline demo.
html=html.replace('const nativeFetch = window.fetch.bind(window);',"""
const demoFetch134=window.fetch.bind(window);
const nativeFetch=(url,...other)=>window.failHistory && url==='/api/history?minutes=5'
 ? Promise.resolve(new Response('',{status:503})) : demoFetch134(url,...other);
""")
with sync_playwright() as pw:
    options={'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    b=pw.chromium.launch(headless=True,args=['--no-sandbox'],**options)
    p=b.new_page(viewport={'width':390,'height':844})
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.set_content(html)
    p.evaluate("document.querySelector('.demo-ribbon').remove()")
    p.locator('#cards .card').first.wait_for()
    p.locator('#overviewPlot').wait_for()
    p.evaluate("clearInterval(updateTimer)")
    p.evaluate('async()=>await apiTail')
    alerts=p.evaluate("""()=>{
      const events=[],send=emitPanelNotification;
      emitPanelNotification=(title)=>events.push(title);
      try {
        const s={channel:1,monitored:true,found:true,readOk:true,state:'НОРМА',temperature:24.8,alarm:90,warning:80};
        const tick=()=>checkAlarms({sensors:[s]});
        browserNotificationPrimed=false;tick();
        Object.assign(s,{stale:true,temperature:null,lastTemperature:24.8});tick();
        if(activeAlarmSignature285({sensors:[s]}))throw Error('false alarm');
        Object.assign(s,{stale:false,temperature:24.8});tick();
        if(events.length)throw Error('transient sample produced notifications');
        Object.assign(s,{stale:true,temperature:null,readOk:false,state:'ОШИБКА ЧТЕНИЯ'});tick();tick();
        Object.assign(s,{stale:false,temperature:24.8,readOk:true,state:'НОРМА'});tick();
        Object.assign(s,{temperature:95,state:'АВАРИЯ'});tick();
        Object.assign(s,{temperature:null,stale:true,lastTemperature:95});tick();
        if(!activeAlarmSignature285({sensors:[s]}))throw Error('alarm lost');
        return events;
      } finally {emitPanelNotification=send}
    }""")
    assert alerts==['Потеря датчика','Датчик восстановлен','Авария'],alerts
    for failed in (False,True,True,False):
        p.evaluate("async fail=>{window.failHistory=fail;await loadAnalytics()}",failed)
        assert p.locator('#overviewNotice').is_visible()==failed
        assert p.locator('#overviewPlot').is_visible()!=failed,(failed,p.evaluate("[historyFailed,analyticsPoints.length,$('overview').hidden,$('overviewPlot').offsetWidth]"),errors)
        assert p.evaluate('analyticsPoints.length===0')==failed
        assert (p.locator('#cards .mini-plot svg').count()==0)==failed
    p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(-1)")
    for q,name in [('телеграм','Telegram'),('телеграмм','Telegram'),('telegram','Telegram'),('ота','Обновление'),('резервная копия','Резервная копия')]:
        p.locator('.settings-search').fill(q)
        assert p.locator('#settingsJump .setting-copy strong').first.inner_text()==name
    p.evaluate("showSetting(11)")
    assert p.locator('#settingsForm .sensor-settings details').count()==3
    assert all(n in p.locator('#settingsForm').inner_text() for n in ['Канал 1','Канал 2','Канал 3'])
    for enabled in (False,True):
        p.evaluate("""async enabled=>{
          const go=tab=>document.querySelector('.nav [data-page='+tab+']').click();
          const set=(k,v)=>{
            const e=document.querySelector('[data-p257='+k+']');
            if(e.type==='checkbox')e.checked=v;else e.value=v;
            e.dispatchEvent(new Event('input',{bubbles:true}));
          };
          go('settings');showSetting(1);set('mobile',enabled?'2':'1');await p257SaveHome();
          showSetting(14);set('meter',enabled);set('limits',enabled);await $('uiSave').onclick();
          go('dashboard');
        }""",enabled)
        for width in (320,390,768,1280):
            p.set_viewport_size({'width':width,'height':844})
            p.wait_for_timeout(100)
            assert p.evaluate('document.documentElement.scrollWidth')<=width+1
            if width<761:
                assert p.evaluate("getComputedStyle($('cards')).gridTemplateColumns.split(' ').length")==1+int(enabled)
            for css in ['.limits','.card-meter']:
                assert p.locator('#cards '+css).first.is_visible()==enabled
    assert not errors,errors
    b.close()
print('PASS: stale sample, confirmed outages, alarm retention, failed and recovered history, search and card toggles')
