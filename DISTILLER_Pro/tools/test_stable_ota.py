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

const prevOtaFetch134=window.fetch;
let remote={schema:1,project:'DISTILLER PRO',board:'ESP32-C3',channel:'stable',
 version:'1.1.34',file:'DISTILLER-PRO-V1.1.34-C3.bin',sha256:'b'.repeat(64),size:1819408};
let offline=false,manifestCalls=0,unexpectedWrites=0;
let manualOta125={capacity:1966080,idle:true,version:'V1.1.21-C3',powerOk:true,powerFresh:true,networkOwner:0,storageReady:true,bootId:123},manualUploads125=0;window.XMLHttpRequest=class{constructor(){this.upload={};}open(m,u){if(m!=='POST'||u!=='/api/ota')throw Error('wrong upload');}setRequestHeader(){}send(body){manualUploads125++;this.status=200;this.responseText=JSON.stringify({ok:true});this.onload();}};
window.fetch=async (url,options={})=>{
 if(url.split('?')[0]==='/api/ota')return new Response(JSON.stringify(manualOta125));
 if(url==='https://kevinglasser911-tech.github.io/DISTILLER-PRO/ota/manifest.json'){
  manifestCalls++;
  return offline?new Response('',{status:503}):new Response(JSON.stringify(remote));
 }
 if(url.includes('/api/ota/online')||url.startsWith('https://')){unexpectedWrites++;throw Error('Unexpected online call')}
 return prevOtaFetch134(url,options)
};
'''
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
    for w in [320,390,1280]:
        page=browser.new_page(viewport={'width':w,'height':844},has_touch=w<=390,is_mobile=w<=390)
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)));dialogs=[];page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
        page.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1))
        page.wait_for_function('fresh283() && apiPending===0');page.evaluate('clearInterval(updateTimer)')
        page.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(9)")
        page.wait_for_function("!apiPending&&onlineCapacity131>0")
        assert page.locator('#onlineOtaPanel').is_visible() and not page.locator('#otaFile').is_visible()
        assert page.locator('#onlineInstall').is_disabled()
        assert page.locator('#onlineAuto,#onlineIncludeRC,#onlineDiag113').count()==0
        assert page.locator('#onlineNotify,#otaBackup,#onlineBackupWarning,#otaBackupWarning').count()==0
        for change in [{'channel':'beta'},{'size':2000000},{'sha256':''},{'file':'factory.bin'},{'board':'ESP32'}]:
            page.evaluate("async change=>{const before=remote;remote={...remote,...change};await $('onlineCheck').onclick();remote=before}",change)
            assert page.locator('#onlineInstall').is_disabled()
        page.evaluate("()=> $('onlineCheck').onclick()")
        assert page.locator('#onlineInstall').is_enabled()
        page.evaluate("manualOta125.version='V1.1.34-C3';onlineRefresh30()")
        page.wait_for_function("!apiPending&&$('onlineInstall').disabled")
        assert page.evaluate('manualUploads125===0 && unexpectedWrites===0')
        page.evaluate("manualOta125.version='V1.1.21-C3'")
        # Dirty fields from all settings pages must not block navigation or OTA.
        page.evaluate("showSetting(12);displayPrefsDirty=true;tftHardwareDirty113=true;settingsDirty=true;dashboardDirty=true;personalDirty=true;haDirty=true;tgDirty=true;intervalDirty=true;apFormDirty=true;wifiFormDirty=true;batterySettingsDirty=true")
        n=len(dialogs)
        page.evaluate("document.querySelector('.nav [data-page=dashboard]').click();document.querySelector('.nav [data-page=settings]').click();showSetting(9)")
        page.wait_for_function('!apiPending&&!onlineRequest');assert len(dialogs)==n
        assert page.evaluate('displayPrefsDirty&&tftHardwareDirty113&&settingsDirty')
        assert not page.evaluate("(()=>{const e=new Event('beforeunload',{cancelable:true});window.dispatchEvent(e);return e.defaultPrevented})()")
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
        page.close()
    browser.close()
