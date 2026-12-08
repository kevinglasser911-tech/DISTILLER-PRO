from playwright.sync_api import sync_playwright
from pathlib import Path
import os
html=(Path(__file__).resolve().parents[1]/'web_source.html').read_text()
mock="""let ha={enabled:false,host:'',port:1883,user:'',period:15,passwordSet:false,status:0};let appearance='';window.appearancePosts=0;window.haChecks=0;window.haPosts=0;window.fetch=async (u,o={})=>{let d;if(u.includes('/api/appearance')){if(o.method==='POST'){appearance=new URLSearchParams(o.body).get('data');window.appearancePosts++;d={ok:true}}else d={data:appearance}}else if(u.includes('/api/ha/check')){window.haChecks++;ha.status=7;d={status:7,queued:true}}else if(u.includes('/api/ha')){if(o.method==='POST'){window.haPosts++;const b=new URLSearchParams(o.body);ha={...ha,enabled:b.get('enabled')==='1',host:b.get('host'),status:3};d={ok:true}}else d=ha;}else if(u.includes('/api/history/storage'))d={mounted:true,restored:true,failed:false,checkpoints:3,writeMs:15};else if(u.includes('/api/history?'))d={points:Array.from({length:60},(_,i)=>({s:i*30,t1:20+i/10,t2:30,t3:null}))};else if(u.includes('/api/events'))d={uptime:500,events:[{s:450,epoch:1765000000,level:2,text:'Авария'},{s:400,epoch:0,previousBoot:true,level:1,text:'Предупреждение'},{s:300,level:0,text:'Информация'}]};else if(u.includes('/api/diagnostics'))d={uptime:500,heap:50000,historyMounted:true};else if(u.includes('/api/personalization'))d={title:'DISTILLER PRO',subtitle:'Stable',build:'',version:'',theme:0};else if(u.includes('/api/dashboard')){if(o.method==='POST'){const q=new URLSearchParams(o.body);window.mockDashboard={visibleMask:Number(q.get('visibleMask')),order:q.get('order').split(',').map(Number)};d={ok:true};}else d=window.mockDashboard||{visibleMask:63,order:[5,0,3,2,1,4]};}else if(u.includes('/api/settings'))d={revision:1,updateInterval:2000};else return new Response('{}',{status:503});return new Response(JSON.stringify(d),{status:200,headers:{'Content-Type':'application/json'}})};"""
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,360,390,760,1280]:
  page=b.new_page(viewport={'width':w,'height':850});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
  page.set_content(html.replace('<head>','<head><script>Object.defineProperty(window,"localStorage",{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})()});'+mock+'</script>',1));page.wait_for_timeout(200)
  page.locator('[data-page=settings]').click();page.wait_for_timeout(120)
  assert page.locator('.setting-row[data-category]').count()==page.evaluate('categories.length');assert not page.locator('.battery-hero').is_visible();assert page.locator('#settingsUtilities').count()==0
  over=[]
  for i in range(17):
   page.evaluate('(i)=>showSetting(i)',i);page.wait_for_timeout(40)
   assert page.locator('.battery-hero').is_visible()==(i==16)
   sw=page.evaluate('document.documentElement.scrollWidth');
   if sw>w+1:over.append((i,sw,page.locator('.settings-crumb').inner_text()))
   page.evaluate('showSetting(-1)')
  page.evaluate('showSetting(13)');page.wait_for_timeout(200)
  assert not page.locator('#haEnabled').is_checked()
  page.locator('#haEnabled').click();page.locator('#haRefresh').click();assert 'Укажите IP' in page.locator('#haNotice').inner_text();assert page.evaluate('haChecks')==0
  page.locator('#haSave').click();assert page.evaluate('haPosts')==0
  page.locator('#haHost').fill('192.168.1.10');page.locator('#haRefresh').click();assert 'Сначала сохраните' in page.locator('#haNotice').inner_text()
  page.locator('#haSave').click();page.wait_for_timeout(200);assert page.locator('#appliedToast').count()==1;assert page.evaluate('haPosts')==1
  page.locator('#haRefresh').click();page.wait_for_timeout(200);assert 'логин или пароль' in page.locator('#haNotice').inner_text();assert page.evaluate('haChecks')==1
  page.locator('[data-page=history]').click();page.wait_for_timeout(180)
  assert page.evaluate('document.documentElement.scrollWidth')<=w+1
  for e in page.locator('.chart-zoom button').all():
   box=e.bounding_box();assert box['x']>=0 and box['x']+box['width']<=w+1
  page.locator('#zoomIn').click();assert page.locator('#zoomValue').inner_text()=='2×';page.locator('#zoomReset').click();assert page.locator('#zoomValue').inner_text()=='1×'
  if w==390: page.screenshot(path='/tmp/dp256-history.png')
  page.locator('[data-page=events]').click();page.wait_for_timeout(150);assert page.locator('#eventList .event').count()==3;assert page.locator('#eventFilter').count()==0;assert 'Предыдущая сессия' in page.locator('#eventList').inner_text();assert page.locator('#eventsExport').count()==0;assert page.locator('#eventsClear').is_visible();assert page.evaluate('document.documentElement.scrollWidth')<=w+1
  if w==390: page.screenshot(path='/tmp/dp256-events.png')
  assert page.locator('.nav button:visible').count()==(4 if w<=760 else 8);page.locator('[data-page=settings]').click();page.locator('.settings-back:visible').count() and page.locator('.settings-back').click()
  (page.locator('#mobileMenuOpen').click() or page.locator('[data-menu-page=diagnostics]').click()) if w<=760 else page.locator('.nav [data-page=diagnostics]').click();page.wait_for_timeout(100);assert page.locator('#rescanSensors').count()==0
  if w<=760:
   for key in ['calculator','manual']:
    page.locator('#mobileMenuOpen').click();assert page.locator('#mobileMenu').is_visible();assert page.locator('#mobileMenuLinks button').count()>=2;page.locator('[data-menu-page='+key+']').click();assert page.locator('#'+key).is_visible();assert not page.locator('#mobileMenu').is_visible()
  else:
   for key in ['calculator','manual']:
    page.locator('.nav [data-page='+key+']').click();assert page.locator('#'+key).is_visible()
  assert not over and not errors,(w,over,errors)
  print('PASS',w,'settings 17, MQTT missing host/save/retry/auth, zoom, events, diagnostics')
  page.close()
 b.close()
