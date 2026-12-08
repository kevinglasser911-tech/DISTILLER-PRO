#!/usr/bin/env python3
"""V30.2 browser tests against the previous device API mock."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1]
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
    for w in [320,390,1280]:
        page=browser.new_page(viewport={'width':w,'height':844},has_touch=w<=390,is_mobile=w<=390,accept_downloads=True)
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
        page.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
        page.wait_for_function('fresh283() && apiPending===0')
        page.evaluate('clearInterval(updateTimer)')
        assert page.locator('#dashboard #dashView29').count()==0
        for mode in ['compact','monitor','normal']:
            page.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(1)")
            assert page.locator('#dashView29').is_visible()
            page.locator('#dashView29').select_option(mode)
            page.evaluate("document.querySelector('.nav [data-page=dashboard]').click()")
            assert page.evaluate('document.body.dataset.dash29')==mode
            assert not page.locator('#dashView29').is_visible()
            assert page.evaluate('document.documentElement.scrollWidth')<=w+1,(w,mode)
            if w>390: assert page.locator('.sidebar').is_visible()
        assert page.locator('#dashArrange29,#dashSave29,#dashCancel29,.dash-handle29').count()==0
        page.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(1)")
        assert page.locator('#dashboardTileEditor .tile-editor-row').count()==6
        page.locator('[data-tile-visible="5"]').uncheck()
        page.locator('[data-tile-down="5"]').click()
        page.locator('#saveDashboardLayout').click()
        page.wait_for_function('!dashboardDirty && mockDashboard.visibleMask===31 && mockDashboard.order[1]===5')
        page.evaluate("document.querySelector('.nav [data-page=dashboard]').click()")
        assert page.locator('#smartPanel').is_hidden()
        page.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(1)")
        page.locator('[data-tile-visible="5"]').check()
        page.locator('#saveDashboardLayout').click()
        page.wait_for_function('!dashboardDirty && mockDashboard.visibleMask===63')
        page.evaluate("document.querySelector('.nav [data-page=dashboard]').click()")
        assert page.locator('#smartPanel').is_visible()
        # Navigation via original desktop controls, including mobile drawer proxies.
        page.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(-1)")
        page.locator('.settings-search').fill('аккумулятор')
        pin=page.locator('.setting-pin29').filter(has=page.locator('[data-setting="16"]')).locator('.setting-favorite')
        pin.click()
        assert pin.get_attribute('aria-pressed')=='true'
        page.locator('.settings-search').fill('')
        assert page.locator('#settingsJump').get_by_text('Избранное',exact=True).is_visible()
        assert page.locator('#settingsJump [data-setting="16"]').is_visible()
        page.evaluate("document.querySelector('.nav [data-page=manual]').click()")
        assert page.locator('#guideGrid .guide-chapter').count()==21
        assert page.locator('#guideGrid svg').count()==4
        assert page.locator('#guideGrid svg:visible').count()==0
        chapter=page.locator('#guideGrid .guide-chapter').filter(has=page.locator('summary').filter(has_text='GitHub — 5.'))
        chapter.locator('summary').first.click()
        assert chapter.locator('summary').filter(has_text='GitHub —').count()>=6
        chapter.locator('summary').filter(has_text='GitHub — 5.').click()
        assert 'Обязательная внутренняя копия перед OTA не создаётся' in chapter.inner_text()
        assert 'GitHub — 4. Проверяем публикацию' in chapter.inner_text()
        assert page.evaluate('document.documentElement.scrollWidth')<=w+1
        page.locator('#guideCollapse29').click()
        page.locator('#guideSearch29').fill('Chat ID')
        assert 0<page.locator('#guideGrid .guide-card:visible').count()<21
        assert page.get_by_text('Telegram — 2. Где взять Chat ID',exact=False).is_visible()
        page.locator('#guideCollapse29').click()
        assert page.locator('#guideGrid .guide-chapter[open]').count()==0
        page.locator('#guideGrid .guide-chapter').nth(1).locator('summary').first.click()
        page.locator('#guideGrid .guide-chapter').nth(1).get_by_text('Показать схему подключения',exact=True).click()
        assert page.locator('#guideGrid svg:visible').count()==1
        assert page.evaluate('document.documentElement.scrollWidth')<=w+1
        page.evaluate("document.querySelector('.nav [data-page=events]').click();")
        page.wait_for_function('!eventsLoading283 && apiPending===0')
        page.evaluate("eventCache=[{level:2,text:'Авария; тест',uptime:10}]")
        page.evaluate('renderEvents()')
        assert 'Авария; тест' in page.locator('#eventList').inner_text()
        assert page.locator('#eventsCsv29,#eventsExport').count()==0
        assert page.evaluate('resetLabel29(9)')=='Падение напряжения (код 9)'
        assert not errors,errors
        print('PASS',w,'views, no direct drag, settings layout hide/reorder/save, favorites, 21 guide chapters, search, diagrams, events, Russian reset label',flush=True)
        page.close()
    browser.close()
