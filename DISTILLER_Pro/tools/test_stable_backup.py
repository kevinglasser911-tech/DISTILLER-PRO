#!/usr/bin/env python3
"""V1.0.5: native validation of legacy full255 records and browser restore flow."""
from pathlib import Path
import re, subprocess, tempfile, os, json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
ino=(root/'DISTILLER_Pro.ino').read_text(); rel=(root/'reliability.h').read_text(); ha=(root/'ha_mqtt.h').read_text(); tg=(root/'telegram_notify.h').read_text()
parts=[re.search(r'struct Settings \{.*?\n\};',ino,re.S).group(),re.search(r'struct HaConfig \{.*?\};',ha).group(),re.search(r'struct TgSettings \{.*?\};',tg).group(),re.search(r'struct FullBackup255 \{.*?\};',rel).group(),re.search(r'static uint32_t crc255\([^\n]+',rel).group(),re.search(r'static bool validateBackup255\([^\n]+',rel).group(),re.search(r'static bool backupEnvelope281\([^\n]+',rel).group(),re.search(r'static bool haRecord281\([^\n]+',ha).group(),tg[tg.index('static bool tgHostValid'):tg.index('static uint8_t tgPreferred122')]+tg[tg.index('static bool tgRecord281'):tg.index('static void tgLoad')]]
code='''#include "settings_guard110.h"
#include <stdint.h>
#include <cstring>
#include <cmath>
#include <cassert>
using std::isfinite;
#define EEPROM_SIZE 1024
#define RESET_SCHEMA_ADDR 1020
#define RESET_SCHEMA_MAGIC 0x54433242UL
#define SETTINGS_MAGIC 0x82661032UL
#define TG_MAGIC 0x2357A601UL
#define TG_ADDR 512
uint32_t chipId32(){return 42;}
'''+ '\n'.join(parts)+'''
void seal(FullBackup255& b){b.crc=0;b.crc=~crc255(~0U,&b,sizeof(b));}
int main(){FullBackup255 b={};b.magic=0x44504235UL;b.chip=42;b.ha.enabled=true;b.ha.port=1883;b.ha.period=15;strcpy(b.ha.host,"broker.local");strcpy(b.ha.password,"test-only");strcpy(b.title,"DISTILLER PRO");Settings c={};c.magic=SETTINGS_MAGIC;c.alarm1=c.alarm2=90;c.warning1=c.warning2=78;memcpy(b.eeprom,&c,sizeof(c));uint32_t marker=RESET_SCHEMA_MAGIC;memcpy(b.eeprom+RESET_SCHEMA_ADDR,&marker,4);TgSettings t={};t.magic=TG_MAGIC;t.mode=1;strcpy(t.token,"1234:test");strcpy(t.chat,"-1234");memcpy(b.eeprom+TG_ADDR,&t,sizeof(t));seal(b);assert(backupEnvelope281(b)&&validateBackup255(b)&&haRecord281(b.ha)&&tgRecord281(t));b.eeprom[140]^=1;assert(!backupEnvelope281(b));b.eeprom[140]^=1;assert(backupEnvelope281(b));b.chip=43;seal(b);assert(!validateBackup255(b)&&validateBackup255(b,true));c.warning1=100;memcpy(b.eeprom,&c,sizeof(c));seal(b);assert(!validateBackup255(b,true)&&backupEnvelope281(b)&&haRecord281(b.ha)&&tgRecord281(t));t.mode=0;assert(tgRecord281(t));t.mode=1;t.token[0]=0;assert(!tgRecord281(t));b.ha.host[0]=0;assert(!haRecord281(b.ha));}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'backup.cpp';f.write_text(code);exe=Path(d)/'backup';subprocess.run(['g++','-std=c++11','-I',str(root),str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'otaCheckpoint281()' not in (root/'ota_update.h').read_text()
assert 'safeClear281()' in ino and 'safeClear281()' in (root/'ota_update.h').read_text()
print('PASS: full255 native CRC, wrong board, invalid full/valid integration records, intentional off, missing secrets',flush=True)
html=(root/'web_source.html').read_text();mock=re.search(r'mock="""(.*?)"""',(root/'tools/test_web_mock.py').read_text(),re.S).group(1)
mock=mock.replace('let d;if(u.includes', '''let d;if(u==='/api/backup/full')return new Response('1234abcd',{status:200});else if(u==='/api/backup/extra')return new Response('1234abcd',{status:200});else if(u==='/api/backup/checkpoint'){d={ok:true,device:'1234abcd',appearance:''};}else if(u==='/api/backup/restore'){const p=Object.fromEntries(new URLSearchParams(o.body));window.restoreWrites.push(p);if(p.confirm==='CHECK_PRIVATE'){if(window.corrupt)return new Response(JSON.stringify({ok:false,error:'Неверная контрольная сумма'}),{status:400});d={ok:true,all:!window.partial,telegram:true,mqtt:true,differentDevice:window.crossBoard,telegramMode:1,mqttEnabled:true};}else return new Response(JSON.stringify({ok:false,rollback:true}),{status:500});}else if(u==='/api/telegram')d={mode:1,mask:23,chat:'-1234',tokenSet:true,keySet:false,state:'ready',testState:'idle'};else if(u==='/api/ha')d={enabled:true,host:'broker.local',port:1883,period:15,user:'test',passwordSet:true,status:4};else if(u.includes''',1)
mock+=''';window.restoreWrites=[];window.crossBoard=false;window.corrupt=false;window.partial=false;Object.defineProperty(window,'localStorage',{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})()});'''
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/lib/chromium/chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,390,1280]:
  page=b.new_page(viewport={'width':w,'height':844},accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_content(html.replace('<head>','<head><script>'+mock+'</script>',1));page.wait_for_timeout(200)
  page.locator('[data-page=settings]').click();page.locator('[data-category="8"]').click();page.locator('[data-setting="7"]').click();page.wait_for_timeout(100)
  assert page.locator('#checkpointLoad').count()==0
  assert page.locator('#backupUnified #fullBackupSave,#backupUnified #fullBackupLoad').count()==2
  assert page.locator('#checkpointRefresh,#otaBackup').count()==0
  with page.expect_download() as dl:page.locator('#fullBackupSave').click()
  data=json.loads(dl.value.path().read_text());assert data['schema']=='full255' and data['device']=='1234abcd' and data['firmwareVersion']==re.search(r'DISTILLER_FIRMWARE_VERSION "([^"]+)"',(root/'DISTILLER_Pro.ino').read_text()).group(1) and data['extra']=='1234abcd' and dl.value.suggested_filename=='DISTILLER-PRO-settings.json'
  def file(d):return {'name':'old.json','mimeType':'application/json','buffer':json.dumps(d).encode()}
  page.locator('#fullBackupFile').set_input_files(file({'schema':'bad'}));assert page.evaluate('restoreWrites.length')==0
  page.evaluate('corrupt=true');page.locator('#fullBackupFile').set_input_files(file(data));page.wait_for_function("document.getElementById('fullBackupNotice').textContent.includes('контрольная сумма')");assert not page.locator('#backupRestorePanel').is_visible()
  page.evaluate('corrupt=false;partial=true;crossBoard=true');page.locator('#fullBackupFile').set_input_files(file(data));page.locator('#backupRestorePanel').wait_for(state='visible');assert page.locator('#backupScope option[value=all]').is_disabled();assert page.locator('#backupScope').input_value()=='integrations';assert page.evaluate('restoreWrites.every(p=>p.confirm===\'CHECK_PRIVATE\')')
  page.locator('#backupScope').select_option('mqtt');page.locator('#backupApply').click();page.wait_for_function("document.getElementById('fullBackupNotice').textContent.includes('прежние настройки восстановлены')");assert page.evaluate('restoreWrites.at(-1).scope')=='mqtt';assert page.evaluate('restoreWrites.at(-1).allowOther')=='1';assert page.evaluate('!Object.hasOwn(restoreWrites.at(-1),"appearance")')
  page.locator('#backupCancel').click();assert not page.locator('#backupRestorePanel').is_visible()
  page.evaluate('crossBoard=false;partial=false');page.locator('#fullBackupFile').set_input_files(file(data));page.locator('#backupRestorePanel').wait_for(state='visible');assert page.locator('#backupScope option[value=all]').is_enabled();assert page.evaluate('document.documentElement.scrollWidth')<=w+1
  page.locator('#backupCancel').click();page.locator('.settings-back').click();page.locator('.settings-back').click();page.locator('[data-category="6"]').click();page.locator('[data-setting="6"]').click();page.wait_for_function("document.getElementById('tgToken').placeholder.includes('сохранён')");assert page.locator('#tgSave').is_enabled();assert page.locator('#tgToken').input_value()=='';page.locator('.settings-back').click();page.locator('[data-setting="13"]').click();page.wait_for_function("!apiPending && !haBusy30");assert page.locator('#haKey30').input_value()=='';assert page.locator('#haHost,#haPass').count()==0;assert not errors,errors
  print('PASS',w,'download, invalid JSON/CRC, preview only, partial restore + rollback, board consent, manual restore, secret fields',flush=True);page.close()
 b.close()
