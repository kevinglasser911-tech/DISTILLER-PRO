#!/usr/bin/env python3
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,os
root=Path(__file__).resolve().parents[1];html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock+=(root/'tools/test_v283.py').read_text().split("mock+='''",1)[1].split("'''",1)[0]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 for w in [390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});p.set_default_timeout(6000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_function('fresh283() && apiPending===0');p.evaluate('clearInterval(updateTimer)')
  p.evaluate('''()=>{status283.sensors[0]={...status283.sensors[0],name:'Улица',temperature:-1,state:'НОРМА',found:true,readOk:true};status283.sensors[1]={...status283.sensors[1],name:'Батарея',temperature:null,lastTemperature:55,stale:true,lastGoodAgeMs:7000,state:'ОШИБКА ЧТЕНИЯ',found:true,readOk:false};render(status283)}''')
  assert '-1.0' in p.locator('[data-sensor-channel="1"] .value').inner_text()
  assert '55.0' in p.locator('[data-sensor-channel="2"] .value').inner_text()
  assert 'последние данные' in p.locator('[data-sensor-channel="2"] .state').inner_text()
  assert 'ОШИБКА ЧТЕНИЯ: Батарея' in p.locator('#alarmBanner').inner_text()
  before=p.locator('#cards').get_attribute('data-channels')
  p.evaluate("status283.sensors[1]={...status283.sensors[1],found:false,state:'НЕТ СВЯЗИ'};render(status283)")
  assert 'НЕТ СВЯЗИ: Батарея' in p.locator('#alarmBanner').inner_text();assert p.locator('#cards').get_attribute('data-channels')==before
  p.evaluate("status283.sensors[1]={...status283.sensors[1],found:true,readOk:true,stale:false,temperature:56,state:'НОРМА'};render(status283)")
  assert '56.0' in p.locator('[data-sensor-channel="2"] .value').inner_text();assert p.locator('#alarmBanner').inner_text()==''
  assert p.evaluate('document.documentElement.scrollWidth')<=w+1;assert not errors,errors
  print('PASS',w,'negative values, stale temperature, separate fault labels, stable cards, recovery',flush=True);p.close()
 b.close()
