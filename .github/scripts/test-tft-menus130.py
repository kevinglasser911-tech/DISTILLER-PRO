from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
html=(root/'docs/demo/index.html').read_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,args=['--no-sandbox'])
 for width in (320,390,1280):
  page=b.new_page(viewport={'width':width,'height':900})
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('dialog',lambda d:d.accept())
  page.set_content(html,wait_until='domcontentloaded')
  page.wait_for_timeout(500)
  for tab in ['dashboard','history','events','archive','settings','calculator','manual']:
   page.evaluate("(tab)=>document.querySelector('.nav [data-page='+tab+']').click()",tab)
   page.wait_for_timeout(60)
   assert page.locator('#'+tab).is_visible(),tab
   assert page.evaluate('document.documentElement.scrollWidth')<=width+2,(width,tab)
  page.evaluate("document.querySelector('.nav [data-page=settings]').click()")
  categories=page.evaluate("categories.length")
  for i in range(categories):
   page.evaluate('(i)=>showSetting(i)',i)
   page.wait_for_timeout(35)
   assert page.evaluate('document.documentElement.scrollWidth')<=width+2,(width,i)
   page.evaluate('showSetting(-1)')
  page.evaluate('showSetting(12)')
  page.wait_for_timeout(250)
  for model in ('0','1'):
   for count in ('1','2','3'):
    for layout in ('0','1','2'):
     sizes=[]
     for font in ('1','0','2'):
      result=page.evaluate("""([model,count,layout,font])=>{window.tftStatus={...demoStatus,sensors:[{channel:1,name:'Батарея',monitored:true,temperature:34.2,state:'НОРМА'},{channel:2,name:'Улица',monitored:true,temperature:-19.8,state:'НОРМА'},{channel:3,name:'Датчик 3',monitored:true,temperature:125,state:'НОРМА'}]};for(const [id,v] of Object.entries({tftModel113:model,displaySensors:count,dp_layout:layout,dp_font:font})){document.getElementById(id).value=v}renderTftPreview();return [...document.querySelectorAll('#tftPreview .tft-temperature130')].map(e=>[+e.dataset.scaleX,+e.dataset.scaleY,e.textContent,+e.getAttribute('textLength')])}""",[model,count,layout,font])
      assert len(result)==int(count),(model,count,layout,font,result)
      assert len({tuple(x[:2]) for x in result})==1,result
      sizes.append(result[0][1])
     assert sizes==sorted(sizes),(model,count,layout,sizes)
  assert not errors,errors
  print('PASS: navigation tabs and settings leaves, TFT fonts/layouts/models at',width,'px')
  page.close()
 b.close()
