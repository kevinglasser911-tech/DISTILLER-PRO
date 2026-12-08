#!/usr/bin/env python3
"""Exercise the actual verified NVS blob writer and guarded LittleFS initialization."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
ino=(root/'DISTILLER_Pro.ino').read_text(); rel=(root/'reliability.h').read_text()
writer=ino[ino.index('static bool storageBlob119('):ino.index('static bool safeClear281()')]
init=rel[rel.index('static void historyInit(){'):rel.index(' HistoryCheckpoint a={},b={};')]+ '\n}'
code=r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <memory>
#include <new>
#include <string>
#include <vector>
using esp_err_t=int;using nvs_handle_t=int;
constexpr int ESP_OK=0,ESP_FAIL=-1,ESP_ERR_NO_MEM=1,ESP_ERR_NVS_NOT_FOUND=2,ESP_ERR_NVS_INVALID_LENGTH=3,NVS_READONLY=0,NVS_READWRITE=1,NO_SPACE=4,IO=5,TYPE=6;
std::vector<uint8_t> disk,pending;bool present=false,corrupt=false;int writes=0,commits=0,fail=0,lastErr=0;std::string area;
void storageNote119(const char* a,int e){area=a;lastErr=e;}
int nvs_open(const char* ns,int mode,int* h){assert(std::string(ns)=="dp28-safe");if(fail==1)return IO;*h=mode;return ESP_OK;}
void nvs_close(int){}
int nvs_get_blob(int h,const char*,void* out,size_t* n){if(fail==2)return TYPE;if(h==NVS_READONLY&&fail==5)return IO;if(!present)return ESP_ERR_NVS_NOT_FOUND;if(*n<disk.size())return ESP_ERR_NVS_INVALID_LENGTH;*n=disk.size();memcpy(out,disk.data(),*n);return ESP_OK;}
int nvs_set_blob(int,const char*,const void* p,size_t n){++writes;if(fail==3)return NO_SPACE;pending.assign((const uint8_t*)p,(const uint8_t*)p+n);return ESP_OK;}
int nvs_commit(int){++commits;if(fail==4)return IO;disk=pending;present=true;if(corrupt)disk[0]^=1;return ESP_OK;}
'''+writer+r'''
struct esp_partition_t {size_t size;};esp_partition_t part{513};constexpr int ESP_PARTITION_TYPE_DATA=1,ESP_PARTITION_SUBTYPE_DATA_SPIFFS=2;
std::vector<uint8_t> fsBytes(513,255);bool partPresent=true,readFailed=false,canMount=false,canInit=true;int readCalls=0,formats=0;bool historyMounted=false;const char* historyState119="";
const esp_partition_t* esp_partition_find_first(int,int,const char* label){assert(std::string(label)=="spiffs");return partPresent?&part:nullptr;}
int esp_partition_read(const esp_partition_t*,size_t off,void* out,size_t n){++readCalls;if(readFailed)return IO;assert(off+n<=fsBytes.size());memcpy(out,fsBytes.data()+off,n);return ESP_OK;}
void yield(){}
struct FS {bool begin(bool format){if(format){++formats;return canInit;}return canMount;}} LittleFS;
'''+init+r'''
int main(){uint8_t v[]={1,2,3};assert(safeWrite281("preota",v,3)&&writes==1&&commits==1);assert(safeWrite281("preota",v,3)&&writes==1);v[0]=4;auto old=disk;for(int f:{1,2,3,4}){fail=f;assert(!safeWrite281("preota",v,3));assert(disk==old&&area=="dp28-safe/preota");}fail=5;assert(!safeWrite281("preota",v,3)&&lastErr==IO);fail=0;v[0]=5;corrupt=true;assert(!safeWrite281("preota",v,3)&&lastErr==ESP_FAIL);corrupt=false;assert(safeWrite281("preota",v,3));
partPresent=false;historyInit();assert(formats==0&&!historyMounted);partPresent=true;readFailed=true;historyInit();assert(formats==0&&!historyMounted);readFailed=false;fsBytes[512]=1;historyInit();assert(formats==0&&!historyMounted);fsBytes[512]=255;historyInit();assert(formats==1&&historyMounted&&std::string(historyState119)=="blank partition initialized");canMount=true;historyInit();assert(formats==1&&historyMounted);canMount=false;canInit=false;historyInit();assert(formats==2&&!historyMounted);}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'test.cpp';f.write_text(code);exe=f.with_suffix('');subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-fsanitize=undefined',str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'nvs_flash_erase' not in ino+rel
print('PASS: actual blob writer: unchanged values, no-space/type/open/commit/readback failures and corrupted readback; actual LittleFS init: absent, unreadable, nonblank last byte, blank, mount success and initialization failure')
