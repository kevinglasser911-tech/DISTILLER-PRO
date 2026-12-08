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
const oldFetch30=window.fetch;const mkRel=(tag,version,order,shaAvailable=true,fits=true)=>({tag,version,order,shaAvailable,fits,sha:shaAvailable?'a'.repeat(64):'',size:100000,notes:'<img src=x onerror=alert(1)> Тест\\n'+('Строка полного описания изменений. '.repeat(40))+'Последняя строка релиза'});const releases=[mkRel('v1.1','V1.1-C3',1),mkRel('V1.0.3-C3','V1.0.3-C3',0),mkRel('v1.0.2','V1.0.2-C3',-1,false),mkRel('v1.0.1','V1.0.1-C3',-1,true,false)];let manualOta125={capacity:1966080,idle:true,version:'V1.1.21-C3',powerOk:true,powerFresh:true,networkOwner:0,storageReady:true,bootId:123},manualUploads125=0;window.XMLHttpRequest=class{constructor(){this.upload={};}open(m,u){if(m!=='POST'||u!=='/api/ota')throw Error('wrong upload');}setRequestHeader(){}send(body){manualUploads125++;this.status=200;this.responseText=JSON.stringify({ok:true});this.onload();}};let mockOnline={installed:'V1.0.3-C3',state:'idle',version:'',message:'Не проверено',releases:[],available:false,busy:false,auto:true,bytes:0,total:0,bootId:123},onlinePosts=[];
window.fetch=async (url,options={})=>{if(url.split('?')[0]==='/api/ota')return new Response(JSON.stringify(manualOta125),{status:200});if(url.split('?')[0]==='/api/ota/online'){if(options.method==='POST'){let p=new URLSearchParams(options.body),a=p.get('action');onlinePosts.push(Object.fromEntries(p));if(a==='check'){mockOnline={...mockOnline,state:'checking',busy:true,message:'Проверка GitHub…'};}else if(a==='prefs'){mockOnline.auto=p.get('auto')==='1';if(p.has('notify'))throw Error('unexpected notify');}else if(a==='install'){const r=releases.find(r=>r.tag===p.get('tag'));if(!r||p.get('version')!==r.version||p.get('sha')!==r.sha||+p.get('size')!==r.size||p.get('allowRollback')!==(r.order<0?'1':'0')||p.get('allowNoSha')!==(r.shaAvailable?'0':'1'))throw Error('wrong release or approval');mockOnline={...mockOnline,version:r.version,state:'downloading',busy:true,message:'Загрузка',bytes:600,total:1000};}}return new Response(JSON.stringify(mockOnline),{status:200,headers:{'Content-Type':'application/json'}});}return oldFetch30(url,options);};
'''
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
    for w in [320,390,1280]:
        page=browser.new_page(viewport={'width':w,'height':844},has_touch=w<=390,is_mobile=w<=390)
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)));dialogs=[];page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
        page.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
        page.wait_for_function('fresh283() && apiPending===0');page.evaluate('clearInterval(updateTimer)')
        page.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(9)")
        page.wait_for_function("onlineData?.installed==='V1.0.3-C3'&&!onlineRequest")
        assert page.locator('#onlineOtaPanel').is_visible() and not page.locator('#otaFile').is_visible()
        assert page.locator('#onlineInstall').is_disabled()
        assert page.locator('#onlineAuto,#onlineIncludeRC,#onlineDiag113').count()==0
        assert page.locator('#onlineNotify,#otaBackup,#onlineBackupWarning,#otaBackupWarning').count()==0
        page.locator('#onlineCheck').click();page.wait_for_function("onlineData?.state==='checking'")
        assert page.locator('#onlineInstall').is_disabled()
        # Regression: catalog already contains installed version when a newer release arrives.
        page.evaluate("mockOnline={...mockOnline,state:'current',version:'V1.0.3-C3',latestVersion:'V1.0.3-C3',busy:false,available:false,releases:releases.slice(1)};onlineRefresh30()")
        page.wait_for_function("onlineData?.state==='current' && !onlineRequest")
        assert page.locator('#onlineReleaseSelect').input_value()=='V1.0.3-C3'
        assert 'Переустановить' in page.locator('#onlineInstall').inner_text()
        page.evaluate("mockOnline={...mockOnline,state:'available',version:'V1.1-C3',latestVersion:'V1.1-C3',busy:false,available:true,releases,message:'Доступна новая версия'};onlineRefresh30()")
        page.wait_for_function("onlineData?.state==='available' && !onlineRequest")
        select=page.locator('#onlineReleaseSelect');btn=page.locator('#onlineInstall')
        assert select.locator('option').count()==4 and btn.is_enabled()
        assert select.input_value()=='v1.1' and 'Обновить' in btn.inner_text()
        select.select_option('V1.0.3-C3');assert 'Переустановить' in btn.inner_text()
        page.evaluate("mockOnline={...mockOnline,releases:[mkRel('v1.2','V1.2-C3',1),...releases],latestVersion:'V1.2-C3',version:'V1.2-C3'};onlineRefresh30()")
        page.wait_for_function("onlineData?.version==='V1.2-C3' && !onlineRequest")
        assert select.input_value()=='v1.2' and btn.inner_text()=='Обновить'
        page.evaluate("mockOnline={...mockOnline,releases,latestVersion:'V1.1-C3',version:'V1.1-C3'};onlineRefresh30()")
        page.wait_for_function("onlineData?.version==='V1.1-C3' && !onlineRequest")
        assert select.input_value()=='v1.1'
        assert page.locator('#dp_autoDim option[value="0"]').evaluate('e=>e.defaultSelected')

        assert 'Последняя строка релиза' in page.locator('#onlineNotes').text_content()
        assert page.locator('#onlineFullNotes').get_attribute('href').endswith('/v1.1')
        page.evaluate("mockOnline={...mockOnline,stale:true};onlineRefresh30()");page.wait_for_function('onlineData?.stale&&!onlineRequest');assert btn.is_disabled()
        page.evaluate("mockOnline={...mockOnline,stale:false};onlineRefresh30()");page.wait_for_function('!onlineData?.stale&&!onlineRequest');assert btn.is_enabled()
        assert 'Обновить' in btn.inner_text() and page.locator('#onlineNotes img').count()==0
        select.select_option('v1.0.1');assert btn.is_disabled()
        select.select_option('V1.0.3-C3');assert 'Переустановить' in btn.inner_text()
        page.evaluate('onlineRefresh30()');page.wait_for_function('!onlineRequest');assert select.input_value()=='V1.0.3-C3'
        page.evaluate("()=>{saveFullBackup=async()=>{throw Error('Unexpected automatic export')};}")
        # Dirty fields from all settings pages must not block navigation or OTA.
        page.evaluate("showSetting(12);displayPrefsDirty=true;tftHardwareDirty113=true;settingsDirty=true;dashboardDirty=true;personalDirty=true;haDirty=true;tgDirty=true;intervalDirty=true;apFormDirty=true;wifiFormDirty=true;batterySettingsDirty=true")
        n=len(dialogs)
        page.evaluate("document.querySelector('.nav [data-page=dashboard]').click();document.querySelector('.nav [data-page=settings]').click();showSetting(9)")
        page.wait_for_function('!apiPending&&!onlineRequest');assert len(dialogs)==n
        assert page.evaluate('displayPrefsDirty&&tftHardwareDirty113&&settingsDirty')
        assert not page.evaluate("(()=>{const e=new Event('beforeunload',{cancelable:true});window.dispatchEvent(e);return e.defaultPrevented})()")
        btn.click();page.wait_for_function("onlineData?.state==='downloading' && !onlineRequest")
        assert len(dialogs)==n+1 and 'Переустановить' in dialogs[-1]
        assert page.evaluate('onlinePosts.at(-1).version')=='V1.0.3-C3' 
        assert page.locator('#onlineProgress').evaluate('e=>e.value')==60 and select.is_disabled()
        page.evaluate("mockOnline={...mockOnline,state:'error',busy:false,message:'SHA-256 не совпадает'};onlineRefresh30()")
        page.wait_for_function("onlineData?.state==='error' && !onlineRequest")
        select.select_option('v1.0.2');page.wait_for_function('!onlineRequest');assert 'Установить' in btn.inner_text() and page.locator('#onlineShaWarning').is_visible()
        page.evaluate('window.confirm=()=>false');before=page.evaluate('onlinePosts.length');btn.click();assert page.evaluate('onlinePosts.length')==before
        page.evaluate('window.confirm=()=>true');btn.click();page.wait_for_function("onlineData?.state==='downloading' && !onlineRequest")
        assert page.evaluate('onlinePosts.at(-1).allowRollback')=='1' and page.evaluate('onlinePosts.at(-1).allowNoSha')=='1'
        assert page.evaluate('onlinePending.expected')=='V1.0.2-C3'
        page.evaluate("mockOnline={...mockOnline,state:'error',busy:false,message:'SHA-256 не совпадает'};onlineRefresh30()")
        page.wait_for_function("onlineData?.state==='error' && !onlineRequest")
        select.select_option('v1.1');page.wait_for_function('!onlineRequest');btn.click();page.wait_for_function("onlineData?.state==='downloading' && !onlineRequest")
        assert page.evaluate('onlinePosts.at(-1).version')=='V1.1-C3'
        page.evaluate("mockOnline={...mockOnline,state:'error',version:'',releases:[],available:false,message:'GitHub: HTTP 404 — релиз или файл не найден'};onlineRefresh30()")
        page.wait_for_function("!onlineRequest && onlineData?.version===''")
        assert page.locator('#onlineInstall').is_disabled()
        assert 'HTTP 404' in page.locator('#onlineNotice').inner_text()
        page.evaluate("mockOnline={...mockOnline,state:'error',busy:false,retrySeconds:125,rateLimited:true,stale:true,releases,message:'GitHub ограничил запросы'};onlineRefresh30()")
        page.wait_for_function('onlineData?.retrySeconds===125&&!onlineRequest')
        assert page.locator('#onlineCheck').is_enabled() and page.locator('#onlineCheck').inner_text()=='Проверить обновления'
        before=page.evaluate('onlinePosts.length');page.locator('#onlineCheck').click();assert page.evaluate('onlinePosts.length')==before and 'Попробуйте позже' in page.locator('#onlineNotice').inner_text()
        assert page.locator('#onlineReleaseSelect option').count()==4 and btn.is_disabled()
        page.evaluate("mockOnline={...mockOnline,retrySeconds:0,rateLimited:false};onlineRefresh30()")
        page.wait_for_function('onlineData?.retrySeconds===0&&!onlineRequest')
        assert page.locator('#onlineCheck').is_enabled()
        page.evaluate("renderSmart256({smartState:[2,2,0],smartReady:true,smartRate:[0,1.3,null],smartFlags:[4,3,0],smartEpisodes:[0,3,0],smartJumps:[0,2,0],wifiRssi:-55,clockSynced:true,battery:{sensorOk:true,voltage:3.91,chargeState:-1,runtimeMinutes:260}})")
        assert 'есть отклонения' in page.locator('#smartSummary').text_content()
        assert 'Повторные сбои' in page.locator('#smartRows').text_content() and 'Почти неизменная' in page.locator('#smartRows').text_content()
        assert 'оценка остатка' not in page.locator('#smartPower').text_content()
        assert page.evaluate('document.documentElement.scrollWidth')<=w+1
        # Synthetic BIN header, not a real firmware image.
        payload=bytearray(32768);payload[0]=0xe9;payload[1]=1;payload[12]=5;payload[32:36]=bytes([0x32,0x54,0xcd,0xab]);marker=b'DISTILLER_FW_VERSION:V1.1.21-C3\x00';payload[64:64+len(marker)]=marker
        page.locator('#otaFile').set_input_files({'name':'test.ino.bin','mimeType':'application/octet-stream','buffer':bytes(payload)})
        page.wait_for_function('otaInspected?.valid===true')
        page.evaluate("manualOta125.storageReady=false;$('otaSend').click()")
        page.wait_for_function("$('otaNotice').textContent.includes('Ошибка хранилища')&&!$('otaSend').disabled");assert page.evaluate('manualUploads125')==0
        page.evaluate("manualOta125.storageReady=true;manualOta125.powerOk=false;manualOta125.powerFresh=false;$('otaSend').click()")
        page.wait_for_function('manualUploads125===1&&otaUploading')
        assert 'Образ записан' in page.locator('#otaNotice').text_content()
        assert not errors,errors
        print('PASS: navigation/online OTA/local BIN with dirty settings, actual storage guard',flush=True)
        print('PASS online OTA mock:',w,'catalog, selection persistence, same version, rollback, no SHA, cancel, update, size guard',flush=True)
        page.close()
    browser.close()
