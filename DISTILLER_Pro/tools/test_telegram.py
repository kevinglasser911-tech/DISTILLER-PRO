#!/usr/bin/env python3
"""Browser mock + native queue tests; no device or Telegram credentials needed."""
from pathlib import Path
import re, subprocess, tempfile, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
s=(root/'telegram_notify.h').read_text()
# Compile the actual queue functions extracted verbatim.
pre=s[s.index('struct TgSettings'):s.index('static void tgReset')]
pre=pre[:pre.index('enum TgOp114')]+pre[pre.index('static uint8_t tgPriority'):]
func=s[s.index('static uint32_t tgEnqueue'):s.index('// Confirm transitions')]
code='''#include <atomic>\n#include <cstdint>\n#include <cstring>\n#include <cstdio>\n#include <cassert>\n#define RESET_SCHEMA_ADDR 1020\nuint32_t millis(){return 100;}\n'''+pre+func+'''
int main(){assert(!tgEnqueue(7,255,"test"));tg.mode=1;tg.mask=127;auto id=tgEnqueue(7,255,"test");assert(id&&tgCount==1);assert(tgEnqueue(7,255,"test")==id&&tgCount==1);tgTestId=id;tgTestState="pending";tgEnqueue(1,0,"alarm");assert(tgQueue[tgPick()].kind==1);tgRemove(0);assert(!strcmp(tgTestState,"dropped"));tgCount=0;for(int i=0;i<8;i++)assert(tgEnqueue(1,i,"alarm"));assert(!tgEnqueue(7,255,"test"));assert(tgCount==8);}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'test.cpp';f.write_text(code);subprocess.run(['g++','-std=c++11',str(f),'-o',str(Path(d)/'test')],check=True);subprocess.run([str(Path(d)/'test')],check=True)
assert 'setInsecure' not in s and 'client.setCACert(tgRoot)' in s
assert 'EEPROM.put(TG_ADDR,next);if(!persistEeprom()){EEPROM.put(TG_ADDR,tg)' in s
print('PASS: native queue, deduplication, alarm priority, full queue; TLS and EEPROM checks')
html=(root/'web_source.html').read_text()
mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock=mock.replace('let d;if(u.includes', '''let d;if(u==='/api/telegram'){if(o.method==='POST'){let b=new URLSearchParams(o.body);window.tgWrites++;if(window.saveFail)return new Response(JSON.stringify({ok:false,error:'Ошибка EEPROM'}),{status:500});window.tgData={...window.tgData,mode:Number(b.get('mode')),preferredMode:Number(b.get('preferredMode')),botConfigured:b.get('bot')==='1',chat:b.get('chat'),relayHost:b.get('relayHost'),keySet:!!b.get('key')||window.tgData.keySet,tokenSet:!!b.get('token')||window.tgData.tokenSet,mask:Number(b.get('mask')),utcQuarter:Number(b.get('utcQuarter')),botEnabled:b.get('mode')==='1'&&b.get('bot')==='1'};d={ok:true};}else d=window.tgData;}else if(u==='/api/telegram/test'){window.testWrites++;let a=new URLSearchParams(o.body).get('action');window.testAction=a;window.tgData={...window.tgData,testState:'pending',state:'clock',testId:10,testChannel:a==='menu'?254:a==='message'?255:Number(a)};d={ok:true,id:10};}else if(u.includes''',1)
mock+='''window.tgWrites=0;window.testWrites=0;window.saveFail=false;window.tgData={mode:0,mask:23,chat:'',tokenSet:false,keySet:false,state:'off',testState:'idle',queued:0,sent:0,failed:0,dropped:0,maxMs:0,freeHeap:50000,largestBlock:25000,minHeap:42000,minBlock:18000};Object.defineProperty(window,'localStorage',{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})()});'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,390,1280]:
  p=b.new_page(viewport={'width':w,'height':844});errors=[];p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));p.wait_for_timeout(200)
  p.locator('[data-page=settings]').click();p.locator('[data-category="6"]').click();p.locator('[data-setting="6"]').click();p.wait_for_timeout(200)
  assert p.locator('#tgUtc128').input_value()=='12';p.locator('#tgPower122').check();p.locator('#tgMode').select_option('1');p.locator('#tgUtc128').select_option('12');p.locator('#tgToken').fill('12345:TEST_TOKEN');p.locator('#tgChat').fill('-123456789');p.locator('#tgTest').click();assert p.evaluate('testWrites')==0
  p.evaluate('saveFail=true');p.locator('#tgSave').click();p.wait_for_timeout(150);assert 'Ошибка EEPROM' in p.locator('#tgNotice').inner_text();assert p.locator('#tgToken').input_value()=='12345:TEST_TOKEN'
  p.evaluate('saveFail=false');p.locator('#tgSave').click();p.wait_for_timeout(150);assert 'сохранён' in p.locator('#tgCredentials').inner_text();assert p.locator('#tgToken').input_value()=='';assert p.evaluate('tgData.utcQuarter')==12
  p.locator('#tgTest').click();p.wait_for_timeout(150);assert 'NTP' in p.locator('#tgTestResult').inner_text();assert p.evaluate('testWrites')==1
  p.evaluate("tgData.state='low_ram';tgData.freeHeap=35000");p.evaluate('tgRefresh(false)');p.wait_for_function('!tgPolling');assert 'Недостаточно' in p.locator('#tgTestResult').inner_text()
  for code,expected in [(400,'Chat ID'),(401,'токен'),(403,'разблокируйте'),(429,'2 минуты'),(-1,'HTTPS')]:
   p.evaluate(f"tgData.testState='failed';tgData.testCode={code};tgData.testTls=-9984");p.evaluate('tgRefresh(false)');p.wait_for_function('!tgPolling');assert expected in p.locator('#tgTestResult').inner_text()
  p.evaluate("tgData.testState='sent';tgData.state='sent'");p.wait_for_timeout(2200);assert 'Тест доставлен' in p.locator('#tgTestResult').inner_text()
  p.locator('#tgMode').select_option('3');assert p.locator('#tgRelay').is_visible() and p.locator('#tgKey').is_visible() and not p.locator('#tgToken').is_visible()
  p.locator('#tgRelayHost').fill('relay.example.com');p.locator('#tgKey').fill('123456789012345678901234');p.locator('#tgSave').click();p.wait_for_timeout(150)
  assert 'relay.example.com' in p.locator('#tgCredentials').inner_text();assert p.locator('#tgKey').input_value()=='';assert p.evaluate('tgData.mode')==3
  p.evaluate("tgData.testState='failed';tgData.testCode=407");p.evaluate('tgRefresh(false)');p.wait_for_function('!tgPolling');assert 'Неверный ключ' in p.locator('#tgTestResult').inner_text()
  p.evaluate("tgData.testCode=502");p.evaluate('tgRefresh(false)');p.wait_for_function('!tgPolling');assert 'Шлюз доступен' in p.locator('#tgTestResult').inner_text()
  p.evaluate("tgData={...tgData,mode:1,chat:'1234567890123',botConfigured:false,botEnabled:false,botCode:0,state:'ready',testState:'idle'};tgDirty=false;tgRefresh(true)");p.wait_for_function("!tgPolling&&$('tgMenu').disabled&&!$('tgTest').disabled");assert not p.locator('#tgBot127').is_checked();assert 'Меню выключено' in p.locator('#tgBotStatus114').inner_text();p.locator('#tgBot127').check();p.locator('#tgSave').click();p.wait_for_function("!tgSaving&&!tgPolling&&tgData.botEnabled");p.evaluate("tgData.botCode=200;tgRefresh(false)");p.wait_for_function("!tgPolling&&!$('tgMenu').hidden&&$('tgTest').textContent==='Тестовое сообщение'");assert 'на связи' in p.locator('#tgBotStatus114').inner_text();p.evaluate("tgData.botCode=409;tgRefresh(false)");p.wait_for_function("!tgPolling&&$('tgBotStatus114').textContent.includes('webhook')");p.evaluate("tgData.botCode=200;tgData.testState='idle';tgRefresh(false)");p.wait_for_function("!tgPolling&&!$('tgMenu').disabled");p.locator('#tgMenu').click();p.wait_for_function("window.testAction==='menu'&&!tgPolling");p.evaluate("tgData.testState='sent';tgRefresh(false)");p.wait_for_function("!tgPolling&&$('tgTestResult').textContent.includes('Меню отправлено')");
  for bit in range(7):
   row=p.locator('.tgTestRow126').nth(bit);assert row.locator('.tgFlag').count()==1 and row.locator('.tgTestKind126').count()==1;row.locator('.tgFlag').uncheck();row.locator('.tgTestKind126').click();p.wait_for_function(f"window.testAction==='{bit}'&&!tgPolling");p.evaluate("tgData.testState='sent';tgRefresh(false)");p.wait_for_function("!tgPolling&&!tgPending126");assert 'Тест доставлен' in row.locator('.tgRowStatus128').inner_text();
  assert not p.locator('#tgRefresh').count()
  p.evaluate("Object.assign(tgData,{botEnabled:true,pollOk:30,pollReused:28,pollMs:120});tgRefresh(false)")
  p.wait_for_function("!tgPolling&&$('tgReuse').textContent.includes('28 из 30')")
  p.locator('#tgStats').evaluate("e=>e.parentElement.open=true")
  assert p.locator('#tgReuse').is_visible() and '120 мс' in p.locator('#tgReuse').inner_text()
  p.evaluate("tgData.botEnabled=false;tgRefresh(false)")
  p.wait_for_function("!tgPolling&&$('tgReuse').hidden")
  assert p.evaluate('document.documentElement.scrollWidth')<=w+1;assert not errors,errors;print('PASS:',w,'save error, saved credentials, test NTP/RAM, HTTP errors, auto refresh success');p.close()
 b.close()
