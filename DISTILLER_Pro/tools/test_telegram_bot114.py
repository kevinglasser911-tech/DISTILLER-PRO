#!/usr/bin/env python3
"""Compile actual Telegram JSON parser and task scheduler against desktop mocks."""
from pathlib import Path
import subprocess, tempfile, json
root=Path(__file__).resolve().parents[1]
mod=(root/'telegram_notify.h').read_text()
# Use libcjson1 ABI, as in test_stable_release.py, without requiring a dev package.
old=(root/'tools/test_stable_release.py').read_text()
abi=old[old.index('extern "C" {'):old.index("\n'''\ncases")]
owner=1234567890123
user={'id':owner,'is_bot':False,'first_name':'Owner'}
chat={'id':owner,'type':'private'}
now=1760000000
msg={'message_id':7,'from':user,'chat':chat,'date':now,'text':'/start'}
cb={'id':'112233','from':user,'message':{**msg,'from':{'id':222,'is_bot':True}},'data':'dp:status'}
def envelope(update):return {'ok':True,'result':[{'update_id':123,**update}]}
cases=[]
for cmd,num in [('/start',1),('/menu',1),('/help',1),('/status',2),('/temp',3),('/battery',4),('/wifi',5),('/events',6),('/info',7),('Привет',1),('/stop',1)]:
 cases.append((envelope({'message':{**msg,'text':cmd}}),True,123,num,0,''))
for cmd,num in [('dp:menu',1),('dp:status',2),('dp:temp',3),('dp:battery',4),('dp:wifi',5),('dp:events',6),('dp:info',7),('dp:stop',0)]:
 cases.append((envelope({'callback_query':{**cb,'data':cmd}}),True,123,num,7 if num else 0,'112233' if num else ''))
for bad in [{**msg,'from':{**user,'id':owner+1}},{**msg,'chat':{'id':owner+1,'type':'private'}},{**msg,'chat':{'id':owner,'type':'group'}},{**msg,'from':{**user,'is_bot':True}},{**msg,'date':now-601},{**msg,'date':now+61},{**msg,'date':0},{**msg,'from':{}},{**msg,'text':None}]:
 cases.append((envelope({'message':bad}),True,123,0,0,''))
for bad in [{**cb,'from':{**user,'id':owner+1}},{**cb,'message':{**msg,'chat':{'id':owner+1,'type':'private'}}},{**cb,'message':{**msg,'message_id':0}},{**cb,'id':'x'*96},{**cb,'id':None}]:
 cases.append((envelope({'callback_query':bad}),True,123,0,0,''))
cases.extend([({'ok':True,'result':[]},True,0,0,0,''),({'ok':False,'result':[]},False,0,0,0,''),({'ok':True,'result':{}},False,0,0,0,''),({'ok':True,'result':[{'update_id':123.5,'message':msg}]},False,0,0,0,''),({'ok':True,'result':[{'update_id':0}]},False,0,0,0,''),({'ok':True,'result':[{'update_id':2147483647}]},False,0,0,0,''),({'ok':True,'result':[{'update_id':1},{'update_id':2}]},False,0,0,0,'')])
header=(root/'telegram_bot114.h').read_text().replace('#include <cJSON.h>',abi)
source='#include <cassert>\n#include <cstdio>\n'+header+'\nint main(){ TgIncoming114 r;\n'
for obj,ok,uid,command,mid,cbid in cases:
 raw=json.dumps(obj,ensure_ascii=False,separators=(',',':'))
 source+=f'assert(tgParseUpdate114(R"JSON({raw})JSON","{owner}",{now},r)=={str(ok).lower()}); assert(r.update=={uid}&&r.command=={command}&&r.message=={mid}&&!strcmp(r.callback,"{cbid}"));\n'
source+=r'''
assert(tgPrivateId114("1234567890123"));assert(tgPrivateId114("4503599627370495"));assert(!tgPrivateId114("4503599627370496"));assert(!tgPrivateId114("-123"));assert(!tgPrivateId114("0"));assert(!tgPrivateId114("abc"));assert(!tgPrivateId114("001"));
assert(!tgParseUpdate114("{\"ok\":true,\"result\":[", "123",1760000000,r));
assert(tgOversizedId114("{\"ok\":true,\"result\":[{\"update_id\":123,\"message\":") ==123);
assert(!tgOversizedId114("{\"ok\":false,\"result\":[{\"update_id\":123,"));
assert(!tgOversizedId114("{\"ok\":true,\"result\":[{\"update_id\":123.5,"));
assert(!tgOversizedId114("{\"ok\":true,\"result\":[{\"update_id\":99999999999,"));
cJSON* kb=cJSON_ParseWithOpts(TG_KEYBOARD114,nullptr,1);assert(kb&&cJSON_IsArray(tgField114(kb,"inline_keyboard")));int buttons=0;for(auto row=tgField114(kb,"inline_keyboard")->child;row;row=row->next)for(auto b=row->child;b;b=b->next){assert(tgCommand114(tgString114(b,"callback_data"),true));assert(tgString114(b,"text"));++buttons;}assert(buttons==8);cJSON_Delete(kb);for(int c=TG_CMD_MENU;c<=TG_CMD_INFO;c++)assert(tgCommand114(tgRefreshData114(c),true)==(c==TG_CMD_MENU?TG_CMD_STATUS:c));
puts("PASS: Telegram command/owner/callback parser, 64-bit ID, invalid and oversized responses, keyboard JSON");}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'parser.cpp';f.write_text(source);exe=Path(d)/'parser';subprocess.run(['g++','-std=c++11',str(f),'-Wl,-l:libcjson.so.1','-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
# Actual loop scheduler, simulated queue/worker lifecycle (no networking).
pre=mod[mod.index('struct TgSettings'):mod.index('static void tgReset')]
pre=pre.replace('static void tgPanelText114(uint8_t command,char* out,size_t cap);','static void tgPanelText114(uint8_t command,char* out,size_t cap){snprintf(out,cap,"panel %u",command);}')
fn=mod[mod.index('static uint32_t tgEnqueue'):mod.index('// Confirm transitions')]
loop=mod[mod.index('static void tgWorkerInit()'):]
mock=r'''
#include <atomic>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cassert>
#include <ctime>
#include <vector>
#include "stability117.h"
#define RESET_SCHEMA_ADDR 1020
static uint32_t tick=100;uint32_t millis(){return tick;}
#define time(x) (1760000000)
#define WL_CONNECTED 3
#define pdTRUE 1
#define pdPASS 1
static bool wifiTrial=false,webWifiScanStarted=false;
static struct {int status(){return WL_CONNECTED;}} WiFi;
static uint32_t freeHeap125=100000;static struct {uint32_t getFreeHeap(){return freeHeap125;}uint32_t getMaxAllocHeap(){return 50000;}} ESP;
static NetGate117 network117;static RamPolicy117 ram117;
static void configTime(int,int,const char*,const char*,const char*){}
struct Queue {size_t size;bool filled=false;std::vector<char> bytes;};using QueueHandle_t=Queue*;
static QueueHandle_t xQueueCreate(int,size_t n){auto q=new Queue;q->size=n;q->bytes.resize(n);return q;}
static void vQueueDelete(QueueHandle_t q){delete q;}
static int xQueueSend(QueueHandle_t q,const void* p,int){memcpy(q->bytes.data(),p,q->size);q->filled=true;return pdTRUE;}
static int xQueueReceive(QueueHandle_t q,void* p,int){if(!q->filled)return 0;memcpy(p,q->bytes.data(),q->size);q->filled=false;return pdTRUE;}
static void xQueueReset(QueueHandle_t q){q->filled=false;}
static bool tgSession=false;static void tgCloseSession(){tgSession=false;}
static void tgWorker(void*){}
static int xTaskCreate(void(*)(void*),const char*,unsigned,void*,int,void*){return pdPASS;}
'''
code=mock+header+pre+fn+loop+r'''
static TgJob job(){TgJob j={};assert(tgBusy&&xQueueReceive(tgJobs,&j,0)==pdTRUE);return j;}
static void complete(TgJob j,int code,TgIncoming114 in=TgIncoming114{}){TgResult r={};r.generation=j.generation;r.id=j.id;r.op=j.op;r.message=j.message;r.command=j.command;r.code=code;r.incoming=in;network117.release(NET_TG117);xQueueSend(tgResults,&r,0);tgDone117.store(true);tgTask();}
int main(){
 tg.mode=1;tg.mask=127;strcpy(tg.chat,"123");strcpy(tg.token,"1:test");
 assert(sizeof(TgSettings)==320&&tgZoneQuarter()==12);tg.zoneTag=128;assert(tgZoneQuarter()==-48);tg.zoneTag=176;assert(tgZoneQuarter()==0);tg.zoneTag=232;assert(tgZoneQuarter()==56);tg.zoneTag=0;
 tgTask();assert(!tgBusy&&!tgJobs);
 tgEnqueue(7,TG_TEST_PLAIN126,"initial test");tgTask();TgJob initial=job();assert(initial.op==TG_NOTIFY114&&!initial.menu);complete(initial,200);assert(!tgBusy);
 tick+=60000;tgTask();assert(!tgBusy);
 tg.mask|=TG_BOT_MASK127;++tgGeneration;tgTask();assert(!tgBusy);tick+=999;tgTask();assert(!tgBusy);tick+=1;tgTask();TgJob poll=job();assert(poll.op==TG_POLL114&&poll.offset==0);
 TgIncoming114 in;in.update=99;in.message=22;in.command=TG_CMD_STATUS;strcpy(in.callback,"42");
 tgEnqueue(1,0,"alarm");complete(poll,200,in);TgJob alarm=job();assert(alarm.op==TG_NOTIFY114&&!strcmp(alarm.text,"alarm"));complete(alarm,200);assert(!tgBusy);
 // The outgoing cooldown must not delay the interactive acknowledgement or edit.
 tick+=100;tgTask();TgJob ack=job();assert(ack.op==TG_ACK114&&!strcmp(ack.callback,"42"));complete(ack,200);assert(!tgBusy);tick+=100;tgTask();TgJob edit=job();assert(edit.op==TG_PANEL114&&edit.message==22&&!strcmp(edit.text,"panel 2"));complete(edit,400);assert(!tgBusy);assert(!tgPending114.command);
 tick+=4999;tgTask();assert(!tgBusy);tick+=1;tgTask();poll=job();assert(poll.op==TG_POLL114&&poll.offset==100);complete(poll,200);assert(tgBotOffset114==100&&tgBotNext114==tick+500);
 // Failure of poll does not suppress notifications. Failure of notification does not suppress poll.
 tick+=499;tgTask();assert(!tgBusy);tick++;tgTask();poll=job();uint32_t prevNext=tgNext;int last=tgLastCode;complete(poll,-1);assert(!tgBusy&&tgBotNext114==tick+5000&&tgNext==prevNext&&tgLastCode==last);
 tgEnqueue(7,TG_TEST_PLAIN126,"independent");tgTask();auto plain=job();assert(plain.op==TG_NOTIFY114);complete(plain,-1);assert(tgBotNext114==tick+5000);
 // Set a future notification retry; the poll still runs on time.
 tgNext=tick+15000;tick+=4999;tgTask();assert(!tgBusy);tick+=1;tgTask();poll=job();assert(poll.op==TG_POLL114);complete(poll,200);assert(!tgBusy);tgCount=0;tgNext=0;
 // Flood control applies globally, including to urgent alerts.
 tick+=2000;tgTask();poll=job();complete(poll,429);tgEnqueue(1,1,"new alarm");tgTask();assert(!tgBusy);tick+=119999;tgTask();assert(!tgBusy);tick+=1;tgTask();alarm=job();assert(alarm.op==TG_NOTIFY114);complete(alarm,200);poll=job();assert(poll.op==TG_POLL114);
 ++tgGeneration;strcpy(tg.chat,"456");complete(poll,200,in);assert(!tgPending114.command&&!tgBusy);
 // Retry edits quickly, at 2 s and 5 s; never retry a new ambiguous send.
 tick+=1000;tgTask();poll=job();TgIncoming114 retry;retry.update=101;retry.message=42;retry.command=TG_CMD_STATUS;complete(poll,200,retry);tick+=100;tgTask();edit=job();assert(edit.message==42);complete(edit,-2);assert(!tgBusy&&tgPending114.message==42);tick+=1999;tgTask();assert(!tgBusy);tick+=1;tgTask();edit=job();complete(edit,503);tick+=4999;tgTask();assert(!tgBusy);tick+=1;tgTask();edit=job();complete(edit,-2);assert(!tgPending114.command&&!tgBusy);
 // Low RAM guard and recovery.
 ++tgGeneration;freeHeap125=40000;tgTask();tick+=1000;tgTask();assert(!tgBusy&&!tgJobs&&tgRamRetry125);freeHeap125=100000;tick+=1999;tgTask();assert(!tgBusy);tick+=1;tgTask();poll=job();complete(poll,200);
 tg.mask=TG_BOT_MASK127;tgEnqueue(7,TG_TEST_PLAIN126,"plain test");tgNext=0;tgTask();plain=job();assert(plain.op==TG_NOTIFY114&&!plain.menu&&!strcmp(plain.text,"plain test"));complete(plain,200);
 tgEnqueue(7,TG_TEST_MENU126,"menu");tgNext=0;tgTask();TgJob menu=job();assert(menu.menu&&menu.command==TG_CMD_MENU);complete(menu,-1);assert(!tgCount&&!tgBusy&&tgBotCode114==-1);
 tgEnqueue(7,TG_TEST_PLAIN126,"after menu fail");tgTask();plain=job();assert(!plain.menu&&plain.op==TG_NOTIFY114);complete(plain,200);
 // Independent queue and manual samples; real events precede manual menu.
 tg.mask=255;tgEnqueue(7,TG_TEST_MENU126,"menu");tgEnqueue(3,0,"normal");assert(tgQueue[tgPick()].kind==3);for(int i=1;i<7;i++)tgEnqueue(3,i,"recovered");assert(tgCount==8);assert(!tgEnqueue(7,TG_TEST_MENU126,"other menu"));assert(tgEnqueue(3,7,"recovered"));for(uint8_t i=0;i<tgCount;i++)assert(tgQueue[i].channel!=TG_TEST_MENU126);tgCount=0;tg.mask=127;++tgGeneration;tgTask();tick+=180000;tgTask();assert(!tgBusy);tg.mask|=TG_BOT_MASK127;++tgGeneration;tgTask();
 tgEnqueue(7,1,"sample alarm");tgNext=0;tgTask();TgJob sample=job();assert(!sample.menu&&!strcmp(sample.text,"sample alarm"));complete(sample,200);
 // OTA reserves network while an already-started Telegram request drains.
 tick+=2000;tgTask();poll=job();assert(poll.op==TG_POLL114);
 tgTask(false);assert(tgBusy);
 TgResult drained={};drained.generation=poll.generation;drained.op=poll.op;drained.code=200;
 network117.release(NET_TG117);xQueueSend(tgResults,&drained,0);tgDone117.store(true);
 tgTask(false);assert(!tgBusy&&!tgJobs&&!tgResults&&network117.owner()==NET_NONE117);
 tick+=5000;tgTask(false);assert(!tgBusy&&!tgJobs);tgTask();poll=job();complete(poll,200);
 tg.mode=3;tgTask();assert(!tgBusy);tg.mode=2;tgTask();assert(!tgBusy);tg.mode=0;tgTask();assert(!tgBusy);
 // Delayed interactive response cannot block a queued manual test.
 tg.mode=1;tg.mask=255;++tgGeneration;tgTask();tgPending114.command=TG_CMD_STATUS;tgBotActionAt114=tick+5000;tgNext=0;
 tgEnqueue(7,TG_TEST_PLAIN126,"during callback delay");tgTask();plain=job();assert(plain.op==TG_NOTIFY114);complete(plain,200);assert(!tgBusy);
 // Bounded polling burst: once two bot requests ran, send queued notification even when poll due.
 tgPending114=TgIncoming114{};tgBotBurst127=2;tgBotNext114=0;tgNext=0;tgEnqueue(7,TG_TEST_PLAIN126,"fairness");tgTask();plain=job();assert(plain.op==TG_NOTIFY114);complete(plain,200);
 // Empty-poll reuse must yield to RAM pressure, OTA, settings, and urgent alerts.
 tgPending114=TgIncoming114{};tgCount=0;tgNext=0;tgBotNext114=0;
 tgTask();poll=job();tgSession=true;complete(poll,200);assert(tgSession);
 tick+=2000;tgTask();poll=job();assert(tgSession);complete(poll,200);
 freeHeap125=77000;tick+=250;tgTask();assert(!tgSession);freeHeap125=100000;
 tick+=1750;tgTask();poll=job();tgSession=true;complete(poll,200);tgTask(false);assert(!tgSession);
 tick+=2000;tgTask();poll=job();tgSession=true;complete(poll,200);++tgGeneration;tgTask();assert(!tgSession);
 tick+=1000;tgTask();poll=job();tgSession=true;complete(poll,200);tgEnqueue(1,1,"priority");tgTask();
 alarm=job();assert(!tgSession&&alarm.op==TG_NOTIFY114);complete(alarm,200);
 tick+=2000;tgTask();poll=job();tgSession=true;complete(poll,200);tick+=3001;tgTask();
 poll=job();assert(!tgSession);tgSession=true;++tgGeneration;complete(poll,200);assert(!tgSession&&!tgPollOk&&!tgPollReused);
 puts("PASS: scheduler adaptive polling, independent retries, alarm priority, callback, no duplicate on failed edit, flood wait, stale generation, RAM, timezone layout and gateway isolation");}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'scheduler.cpp';f.write_text(code);exe=Path(d)/'scheduler';subprocess.run(['g++','-std=c++11','-I',str(root),str(f),'-Wl,-l:libcjson.so.1','-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'setInsecure' not in mod and 'client.setCACert(tgRoot)' in mod
assert 'tgPanelText114(job.command' in mod and 'getUpdates' in mod and 'answerCallbackQuery' in mod and 'editMessageText' in mod
# Actual HTTP request builder and bounded response stream, mock Arduino transport.
transport=mod[mod.index('// Limit incoming JSON'):mod.index('// Worker owns only')]
jobdef=mod[mod.index('enum TgOp114'):mod.index('struct TgResult')]
mock2=r'''
#include <cassert>
#include <cstdio>
#include <memory>
#include <string>
#include <vector>
#include <cstdint>
#include <cstring>
class String:public std::string{public:using std::string::string;String(const std::string& s):std::string(s){}String(uint32_t n):std::string(std::to_string(n)){}void replace(const char* a,const char* b){size_t pos=find(a);while(pos!=npos){std::string::replace(pos,strlen(a),b);pos=find(a,pos+strlen(b));}}};
static String jsonEscape(const char* s){String r;for(;*s;s++){if(*s=='"'||*s=='\\')r+='\\';if(*s=='\n')r+="\\n";else r+=*s;}return r;}
class Stream{public:virtual ~Stream(){};virtual int available()=0;virtual int read()=0;virtual int peek()=0;virtual void flush()=0;virtual size_t write(uint8_t)=0;virtual size_t write(const uint8_t*,size_t)=0;};
static unsigned heap=100000,block=50000;static struct {unsigned getFreeHeap(){return heap;}unsigned getMaxAllocHeap(){return block;}} ESP;
static constexpr unsigned TG_MIN_HEAP=65000,TG_MIN_BLOCK=28000;static const int TG_RAM_WAIT117=-1001;static const char tgRoot[]="CA";
class WiFiClientSecure{public:void setCACert(const char* p){assert(!strcmp(p,"CA"));}void setHandshakeTimeout(unsigned n){assert(n==15);}int lastError(char*,size_t){return -42;}};
static struct {template<class... A>void printf(const char*,A...){}} Serial;
static String lastUrl,lastBody,response;static int responseCode=200;static bool transportError=false;static unsigned calls=0;
static bool connected=true;
class HTTPClient{public:bool connected(){return ::connected;}void setReuse(bool enabled){assert(enabled);}bool setURL(const String& path){lastUrl=path;return true;}void setConnectTimeout(int n){assert(n==8000);}void setTimeout(int n){assert(n==12000);}bool begin(WiFiClientSecure&,const String& url){lastUrl=url;++calls;return true;}void addHeader(const char*,const char*){}int POST(const String& body){lastBody=body;return responseCode;}int writeToStream(Stream* sink){if(transportError)return -1;size_t n=sink->write((const uint8_t*)response.data(),response.size());return n==response.size()?(int)n:-1;}void end(){}};
'''
code=mock2+header+jobdef+transport+r'''
int main(){TgJob job={};strcpy(job.chat,"1234567890123");strcpy(job.token,"1:test");strcpy(job.text,"hello \"world\"\nline");job.command=TG_CMD_TEMP;int tls=0;
 assert(tgPanelHttp114(job,tls)==200&&lastUrl.find("/sendMessage")!=String::npos);auto j=cJSON_ParseWithOpts(lastBody.c_str(),nullptr,1);assert(j&&!strcmp(tgString114(j,"chat_id"),job.chat)&&!strcmp(tgString114(j,"text"),job.text));auto row=tgField114(tgField114(j,"reply_markup"),"inline_keyboard")->child;while(row->next)row=row->next;assert(!strcmp(tgString114(row->child,"callback_data"),"dp:temp"));cJSON_Delete(j);
 job.message=22;responseCode=400;response="{\"ok\":false,\"description\":\"Bad Request: message is not modified\"}";assert(tgPanelHttp114(job,tls)==200&&lastUrl.find("/editMessageText")!=String::npos);response="{\"ok\":false,\"description\":\"not found\"}";assert(tgPanelHttp114(job,tls)==400);j=cJSON_ParseWithOpts(lastBody.c_str(),nullptr,1);assert(j&&tgField114(j,"message_id")->valueint==22);cJSON_Delete(j);
 job.op=TG_POLL114;responseCode=200;response="{}";
 {TgBody114 b;assert(tgBotHttp114(job,"getUpdates","{}",&b,tls)==200);}
 unsigned opened=calls;job.op=TG_ACK114;strcpy(job.callback,"123");responseCode=200;assert(tgAckHttp114(job,tls)==200&&lastUrl.find("/answerCallbackQuery")!=String::npos);j=cJSON_ParseWithOpts(lastBody.c_str(),nullptr,1);assert(j&&!strcmp(tgString114(j,"callback_query_id"),"123"));cJSON_Delete(j);
 assert(calls==opened&&tgSession);job.op=TG_PANEL114;assert(tgPanelHttp114(job,tls)==200&&calls==opened&&!tgSession);
 job.op=TG_POLL114;
 {TgBody114 b;response=std::string(9000,'x');assert(tgBotHttp114(job,"getUpdates","{}",&b,tls)==200&&b.overflow&&strlen(b.text())==8192);}
 {TgBody114 b;transportError=true;assert(tgBotHttp114(job,"getUpdates","{}",&b,tls)==-2);transportError=false;}
 // Empty polls stay inline. Chunked updates preserve the prefix when growing.
 {TgBody114 data;const uint8_t bytes[65]={1};heap=8000;
  assert(data.write(bytes,64)==64&&!data.noMemory&&data.text()[64]==0);
  assert(!data.write(bytes,1)&&data.noMemory&&!data.overflow);heap=100000;}
 {TgBody114 data;std::string prefix(64,'x'),tail(8128,'y');
  assert(data.write((const uint8_t*)prefix.data(),64)==64);
  assert(data.write((const uint8_t*)tail.data(),8128)==8128);
  assert(!data.overflow&&data.text()==prefix+tail);
  assert(!data.write('z')&&data.overflow&&strlen(data.text())==8192);}
 // Real worker release policy with a simulated HTTP/1.1 server.
 response=R"({"ok":true,"result":[]})";opened=calls;
 for(int i=1;i<=30;++i){
  TgBody114 b;TgIncoming114 in;
  bool reused=false;
  assert(tgBotHttp114(job,"getUpdates","{}",&b,tls,&reused)==200);
  assert(reused==(i%15!=1));
  assert(tgParseUpdate114(b.text(),job.chat,1760000000,in)&&!in.update);
  tgFinishBotHttp(job,200,in);assert(bool(tgSession)==(i%15!=0));
 }
 assert(calls==opened+2);
 {TgBody114 b;assert(tgBotHttp114(job,"getUpdates","{}",&b,tls)==200);}
 connected=false;opened=calls;
 {TgBody114 b;assert(tgBotHttp114(job,"getUpdates","{}",&b,tls)==200);}
 assert(calls==opened+1);connected=true;
 tgFinishBotHttp(job,-2,TgIncoming114{});assert(!tgSession);
 unsigned before=calls;heap=40000;assert(tgPanelHttp114(job,tls)==TG_RAM_WAIT117&&calls==before);
 puts("PASS: actual HTTP payload builder, current-page refresh, ACK, unchanged/deleted message, bounded stream and RAM guard");}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'transport.cpp';f.write_text(code);exe=Path(d)/'transport';subprocess.run(['g++','-std=c++11','-I',str(root),str(f),'-Wl,-l:libcjson.so.1','-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
