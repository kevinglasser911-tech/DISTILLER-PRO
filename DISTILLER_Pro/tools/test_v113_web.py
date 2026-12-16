#!/usr/bin/env python3
"""Browser integration of actual HTML, mocked GitHub and hardware API."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1];html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
mock+='''
const baseFetch113=window.fetch;let hw113={ok:true,model:0,tab:0,rotation:1,invert:1,activeModel:0,pending:false},hwPosts113=[];let otaPosts113=[];const rc113={tag:'V1.1.4-RC',version:'V1.1.4-C3',prerelease:true,order:1,shaAvailable:true,sha:'a'.repeat(64),size:1700000,fits:true,notes:'RC тест'};let cat113={installed:'V1.1.3-C3',state:'available',version:rc113.version,latestVersion:rc113.version,noticeVersion:rc113.version,available:true,noticeFits:true,busy:false,auto:true,includeRC:true,capacity:1900000,lastCheckAgeSec:5,lastHttp:200,clockSynced:true,freeHeap:90000,maxAlloc:50000,releases:[rc113],bootId:1,retrySeconds:0};
window.fetch=async (url,options={})=>{const path=url.split('?')[0];if(path==='/api/display/hardware'){if(options.method==='POST'){let p=Object.fromEntries(new URLSearchParams(options.body));hwPosts113.push(p);for(let k of ['model','tab','rotation','invert'])hw113[k]=+p[k];hw113.pending=true;return new Response(JSON.stringify({ok:true}));}return new Response(JSON.stringify(hw113));}if(path==='/api/ota/online'){if(options.method==='POST'){let p=Object.fromEntries(new URLSearchParams(options.body));otaPosts113.push(p);if(p.action==='channel'){cat113.includeRC=p.includeRC==='1';cat113.releases=cat113.includeRC?[rc113]:[];cat113.available=cat113.includeRC;}if(p.action==='install'){cat113.state='downloading';cat113.busy=true;}}return new Response(JSON.stringify(cat113));}return baseFetch113(url,options);};
'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox']);
 for w in [390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283() && apiPending===0');p.evaluate('clearInterval(updateTimer)')
  p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(12)");p.wait_for_function('tftHardwareLoaded113&&!tftHardwareBusy113');p.locator('#tftHardware113 summary').click();assert p.locator('#tftModel113').is_visible();p.locator('#tftModel113').select_option('1');assert p.locator('#tftInvert113').input_value()=='0';assert p.locator('#tftTab113').is_visible();p.locator('#tftTab113').select_option('2');p.locator('#tftRotation113').select_option('3');assert p.locator('#tftPreview svg').get_attribute('viewBox')=='0 0 160 128';p.locator('#tftHardwareSave113').click();p.wait_for_function('hwPosts113.length===1&&!tftHardwareBusy113');assert p.evaluate('hwPosts113[0]')=={'model':'1','tab':'2','rotation':'3','invert':'0'};assert 'перезапустите' in p.locator('#tftHardwareNotice113').inner_text();p.locator('#tftHardwareReload113').click();p.wait_for_function('!tftHardwareBusy113');assert p.locator('#tftModel113').input_value()=='1' and 'ST7789' in p.locator('#tftHardwareActive').inner_text();
  p.evaluate('showSetting(9)');p.wait_for_function('!onlineRequest&&!apiPending')
  assert p.locator('#onlineIncludeRC,#onlineAuto,#onlineDiag113').count()==0
  assert p.locator('#onlineInstall').is_disabled()
  assert p.evaluate("()=>{try{parseBrowserManifest131({channel:'beta',version:'1.1.4-RC'});return false}catch{return true}}")
  assert p.evaluate('document.documentElement.scrollWidth')<=w+1 and not errors,errors
  p.close();print('PASS',w,'TFT hardware selection and stable OTA controls')
 b.close()
