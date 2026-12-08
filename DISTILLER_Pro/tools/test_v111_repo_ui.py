from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1]
# Use exactly the same Python string escaping as the existing OTA browser test.
exec((root/'tools/test_stable_ota.py').read_text().split('with sync_playwright() as pw:',1)[0])
mock=mock.replace("else if(a==='prefs')", "else if(a==='repo'){let repo=p.get('repo').replace(/^https:\\/\\/github\\.com\\//,'').replace(/\\/$/,'');mockOnline={...mockOnline,repo,state:'idle',releases:[],version:'',available:false,message:'Сервер сохранён'};}else if(a==='prefs')")
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283() && apiPending===0');p.evaluate('clearInterval(updateTimer)');p.evaluate("document.querySelector('.nav [data-page=settings]').click();showSetting(9)");p.wait_for_function('onlineData && !onlineRequest')
  p.locator('#onlineServerDetails summary').click();p.locator('#onlineRepoEdit').click();p.locator('#onlineRepoInput').fill('https://github.com/example/myrepo/');p.locator('#onlineRepoSave').click();p.wait_for_function("onlineData?.repo==='example/myrepo'&&!onlineActionPending")
  assert p.locator('#onlineRepoLabel').inner_text()=='github.com/example/myrepo';assert p.locator('#onlineRepoLink').get_attribute('href')=='https://github.com/example/myrepo/releases';assert p.locator('#onlineInstall').is_disabled();assert p.locator('#onlineRepoForm').is_hidden()
  p.evaluate("mockOnline={...mockOnline,state:'available',version:'V1.1-C3',available:true,releases};onlineRefresh30()");p.wait_for_function("onlineData?.state==='available'&&!onlineRequest");assert p.locator('#onlineFullNotes').get_attribute('href')=='https://github.com/example/myrepo/releases/tag/v1.1'
  p.locator('#onlineRepoEdit').click();assert p.locator('#onlineRepoInput').input_value()=='example/myrepo';assert p.evaluate('document.documentElement.scrollWidth')<=w+1
  p.locator('#onlineRepoReset').click();p.wait_for_function("onlineData?.repo==='kevinglasser911-tech/DISTILLER-PRO'&&!onlineActionPending");assert p.locator('#onlineRepoForm').is_hidden();assert p.locator('#onlineInstall').is_disabled();assert not errors,errors
  print('PASS',w,'repo edit, save, dynamic links, reset, width',flush=True);p.close()
 b.close()
