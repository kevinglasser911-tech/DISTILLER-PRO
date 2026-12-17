"""Regression cases for chart timestamps, touch tips and the two TFT preview sizes."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
html = (root / 'docs/demo/index.html').read_text()
with sync_playwright() as pw:
    opts = {'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    browser = pw.chromium.launch(headless=True, args=['--no-sandbox'], **opts)
    for width in (1280, 390, 320):
        mobile = width < 500
        p = browser.new_page(viewport={'width': width, 'height': 980},
                             timezone_id='Europe/Moscow', has_touch=mobile)
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.set_content(html)
        p.locator('#cards .card').first.wait_for()
        p.evaluate("document.querySelector('.nav [data-page=history]').click()")
        p.evaluate('async()=>{await apiTail;await loadHistory()}')
        p.evaluate('clearInterval(updateTimer);pollJobs118.clear()')
        p.evaluate('async()=>await apiTail')
        assert p.evaluate('historyClock136.synced')
        times = p.evaluate("""()=>{
          const epoch = Date.parse('2026-12-16T21:02:00Z')/1000;
          const meta = {historyNow:267960,bootStart:267720,epochNow:epoch};
          historyClock136=historyAnchor136(meta);
          const result=[sampleText136(267780),sampleText136(267960),sampleText136(267419)];
          // Simulate the browser receiving the history at the fixture time.
          // Exercise the real fallback, including its default receipt timestamp.
          const realNow = Date.now;
          try {
            Date.now = () => epoch*1000;
            historyClock136=historyAnchor136({...meta,epochNow:0});
            result.push(sampleText136(267780));
          } finally {
            Date.now = realNow;
          }
          historyClock136=historyAnchor136({});
          result.push(sampleText136(267780));
          historyClock136=historyAnchor136(meta);
          historyCache=[267390,267420,267720,267750,267780,267960].map(s=>({s,t1:16.7,t2:-7.7,t3:null}));
          drawHistory(historyCache);
          return result;
        }""")
        assert times == [['23:59:00','16.12 · 3 мин назад'],['00:02:00','Сегодня · Только что'],
                         ['До перезапуска','Время не сохранено'],['≈ 23:59:00','16.12 · 3 мин назад'],
                         ['Архив','Время не сохранено']], times
        chart = p.locator('#historyChart')
        tip = p.locator('#historyTooltip')
        chart.scroll_into_view_if_needed()
        assert p.evaluate('document.documentElement.scrollWidth') <= width
        def inspect(part):
            r = chart.bounding_box()
            plot = p.evaluate('historyPlot')
            x = r['x'] + plot['left'] + part * (plot['right'] - plot['left'])
            y = r['y'] + (plot['top'] + plot['bottom'])/2
            if mobile:
                p.touchscreen.tap(x,y)
            else:
                p.mouse.move(x,y)
            if not tip.is_visible():
                return ''
            box = tip.bounding_box()
            assert r['x'] <= box['x'] and box['x']+box['width'] <= r['x']+r['width']+2
            return tip.text_content()
        assert 'До перезапуска' in inspect(0)
        assert 'Перерыв в записи' in inspect(180/570)
        t = inspect(390/570)
        assert '23:59:00' in t and '-7.7 °C' in t and '16.7 °C' in t, (width,t,errors)
        p.evaluate("$('chartChannel').value='t2';drawHistory(historyCache)")
        t = inspect(1)
        assert '00:02:00' in t and '-7.7 °C' in t and '16.7 °C' not in t
        p.evaluate("drawHistory(historyCache.slice(-1))")
        assert not inspect(.1)
        assert '00:02:00' in inspect(.5)
        p.keyboard.press('Escape')
        assert not tip.is_visible()
        p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(12)")
        p.evaluate('async()=>{await apiTail;await loadDisplayPreferences(true);await apiTail}')
        p.evaluate("""()=>{
          window.tftStatus={...demoStatus,panelIp:'192.168.100.254',wifiRssi:-58,
             clockEpoch:Date.parse('2026-12-16T21:02:00Z')/1000};
          $('dp_nightOffset').value=12;$('tftModel113').value=0;
          $('dp_showIp').value=1;$('dp_showWifi').value=0;
          renderTftPreview();
        }""")
        preview=p.locator('#tftPreview svg')
        assert 'IP 192.168.100.254' in preview.text_content() and '00:02' in preview.text_content(), (preview.text_content(),p.evaluate("[$('dp_nightOffset').value,window.tftStatus?.panelIp,window.tftStatus?.clockEpoch]"))
        assert 'энкодер' not in preview.text_content().lower()
        assert preview.evaluate("""svg=>Array.from(svg.querySelectorAll('text')).every(el=>{
          const b=el.getBBox();return b.x>=0 && b.x+b.width<=320 && b.y>=0 && b.y+b.height<=240})""")
        p.evaluate("$('dp_showIp').value=0;window.tftStatus.clockEpoch=null;renderTftPreview()")
        assert '192.168.' not in preview.text_content() and '--:--' in preview.text_content()
        p.evaluate("$('tftModel113').value=1;$('dp_showIp').value=1;renderTftPreview()")
        assert preview.get_attribute('viewBox')=='0 0 160 128'
        assert '192.168.100.254' in preview.text_content()
        assert not errors, errors
        p.close()
    browser.close()
print('PASS: history local dates, fallback, reboot, gaps, channel filter, mouse and touch, TFT IP')
