#!/usr/bin/env python3
"""Run the actual catalog logic against a chunked, simulated HTTP stream."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'online_ota.h').read_text()
structs=s[s.index('static constexpr unsigned onlineListLimit'):s.index('static OnlineAsset onlineJobRelease')]
clear=s[s.index('static void onlineClearCatalog'):s.index('static std::atomic<unsigned>')]
read=s[s.index('static bool onlineReadCatalogOnce'):s.index('static uint32_t onlineWaitMs')]
code=r'''#include <cassert>
#include <cstring>
#include <cstdio>
#include <string>
#include <atomic>
#include <memory>
#include <utility>
#include "ota_guard.h"
#include "online_array107.h"
struct esp_partition_t {};
'''+structs+clear+r'''
static std::atomic<bool> onlineCancel{false};static std::atomic<unsigned> onlineScanned{0};
static int onlineHttpStatus=200;static unsigned calls=0;static std::string body;static size_t cursor=0;static bool limited=false, fallback=false, pauseRead=false, paused=false, alwaysZero=false;static unsigned tick=1000;struct {int remaining=-1;} onlineResponseHeaders;
static constexpr const char onlineReleaseUrl[]="https://api.github.com/repos/example/example/releases?per_page=8";
struct String:std::string { using std::string::string; String(unsigned n):std::string(std::to_string(n)){} size_t lastIndexOf(char c){return rfind(c);} void remove(size_t i){erase(i);} };static unsigned millis(){return tick;}
#define ESP_ERR_HTTP_EAGAIN 0x7007
#define pdMS_TO_TICKS(x) (x)
static void vTaskDelay(unsigned n){tick+=n;}
static bool lowRam=false;struct {unsigned getFreeHeap(){return lowRam?10000:80000;}unsigned getMaxAllocHeap(){return 40000;}} ESP;
static void onlineSample115(){}
static bool onlineTransient(){return onlineHttpStatus==0;}
static void onlineText(char* dst,size_t n,const char* s){snprintf(dst,n,"%s",s);}
static void onlineFailure(char* dst,size_t n){onlineText(dst,n,"rate limited");}
static int* onlineOpen(const String& url,int64_t& len){++calls;cursor=0;paused=false;if(url.find("/releases/latest")!=std::string::npos){if(fallback||lowRam)body="{\"v\":4}";}else assert(url.find("per_page=8")!=std::string::npos);if(limited){onlineHttpStatus=429;return nullptr;}onlineHttpStatus=200;len=body.size();static int c;return &c;}
static bool esp_http_client_is_complete_data_received(int*){return cursor==body.size();}
static int esp_http_client_read(int*,char* dst,size_t cap){if(alwaysZero)return 0;if(pauseRead&&!paused){paused=true;return -ESP_ERR_HTTP_EAGAIN;}size_t n=std::min((size_t)17,std::min(cap,body.size()-cursor));memcpy(dst,body.data()+cursor,n);cursor+=n;return (int)n;}
static void onlineClose(int*){}
static bool onlineParse(const char* item,OnlineRelease& r,const char**,bool*,bool* parsed,size_t){int v=0;*parsed=true;if(sscanf(item,"{\"v\":%d}",&v)!=1||v<=0)return false;snprintf(r.version,sizeof(r.version),"V1.0.%d-C3",v);r.available=true;return true;}
'''+read+r'''
int main(){OnlineResult r={};body="[{\"v\":1},{\"v\":3},{\"v\":2},{\"v\":3}]";assert(onlineReadCatalog(r)&&calls==1&&r.catalog.count==3&&r.catalog.skipped==1&&r.catalog.complete);assert(!strcmp(r.catalog.items[0].version,"V1.0.3-C3"));
 body="[";for(int i=1;i<=8;i++){if(i>1)body+=",";body+="{\"v\":"+std::to_string(i)+"}";}body+="]";calls=0;assert(onlineReadCatalog(r)&&calls==1&&r.catalog.count==8&&r.catalog.limited);assert(!strcmp(r.catalog.items[0].version,"V1.0.8-C3"));assert(!strcmp(r.catalog.items[7].version,"V1.0.1-C3"));
 body="[]";calls=0;assert(!onlineReadCatalog(r)&&calls==1&&r.catalog.complete&&!r.catalog.count);
 body="[{\"v\":1}";calls=0;assert(!onlineReadCatalog(r)&&calls==2&&r.catalog.partial&&onlineHttpStatus==200);
 calls=0;body="[{\"v\":1}";fallback=true;assert(onlineReadCatalog(r)&&calls==2&&r.catalog.limited&&r.catalog.complete&&strstr(r.catalog.fallbackReason,"незавершённый JSON")&&!strcmp(r.catalog.items[0].version,"V1.0.4-C3"));fallback=false;
 // A malformed list must not be accepted as the canonical single latest object.
 body="[{\"v\":1}";calls=0;assert(!onlineReadCatalog(r)&&calls==2&&r.catalog.partial);
 body="[{\"v\":1},{\"v\":4}]";
 calls=0;pauseRead=true;assert(onlineReadCatalog(r)&&calls==1&&r.catalog.complete);pauseRead=false;
 calls=0;alwaysZero=true;assert(!onlineReadCatalog(r)&&calls==2&&strstr(r.message,"тайм-аут"));alwaysZero=false;
 lowRam=true;calls=0;assert(!onlineReadCatalog(r)&&calls==2&&strstr(r.message,"RAM"));lowRam=false;
 limited=true;calls=0;assert(!onlineReadCatalog(r)&&calls==1&&onlineHttpStatus==429);onlineCancel=true;calls=0;assert(!onlineReadCatalog(r)&&calls==0);
 puts("PASS: actual catalog logic with mock stream: one request, sorting, deduplication, 8 limit, smaller fallback, EAGAIN and timeout, empty/truncated, 429 and cancellation");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'catalog.cpp';p.write_text(code);exe=Path(d)/'catalog';subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
