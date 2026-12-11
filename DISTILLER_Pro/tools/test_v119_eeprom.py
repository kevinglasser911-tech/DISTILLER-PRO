#!/usr/bin/env python3
"""Compile actual EEPROM-compatible backend with fault-injected NVS."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
 p=Path(d); (p/'esp_err.h').write_text('''#pragma once
using esp_err_t=int;
constexpr int ESP_OK=0,ESP_FAIL=-1,ESP_ERR_INVALID_SIZE=1,ESP_ERR_INVALID_STATE=2,ESP_ERR_NO_MEM=3,ESP_ERR_NVS_NOT_FOUND=4,ESP_ERR_NVS_INVALID_LENGTH=5,NO_SPACE=6,IO=7;
''');(p/'nvs.h').write_text('''#pragma once
#include "esp_err.h"
#include <cstddef>
using nvs_handle_t=int;
constexpr int NVS_READONLY=0,NVS_READWRITE=1;
int nvs_open(const char*,int,nvs_handle_t*);void nvs_close(int);int nvs_get_blob(int,const char*,void*,size_t*);int nvs_set_blob(int,const char*,const void*,size_t);int nvs_commit(int);
''');(p/'main.cpp').write_text('''#include <cassert>
#include <vector>
#include <string>
#include "verified_eeprom119.h"
std::vector<uint8_t> disk,pending;bool exists=false,hasPending=false,corrupt=false,missingReadback=false;int writes=0,commits=0,fail=0;
int nvs_open(const char* ns,int mode,nvs_handle_t* h){assert(std::string(ns)=="eeprom");if(fail==1)return IO;if(!exists&&mode==NVS_READONLY)return ESP_ERR_NVS_NOT_FOUND;*h=mode;return ESP_OK;}
void nvs_close(int){}
int nvs_get_blob(int h,const char* key,void* out,size_t* n){assert(std::string(key)=="eeprom");if(fail==2)return IO;if(missingReadback&&h==NVS_READONLY)return ESP_ERR_NVS_NOT_FOUND;if(!exists)return ESP_ERR_NVS_NOT_FOUND;if(!out){*n=disk.size();return ESP_OK;}if(*n<disk.size()){*n=disk.size();return ESP_ERR_NVS_INVALID_LENGTH;}*n=disk.size();memcpy(out,disk.data(),*n);return ESP_OK;}
int nvs_set_blob(int,const char* key,const void* ptr,size_t n){assert(std::string(key)=="eeprom");++writes;if(fail==3)return NO_SPACE;pending.assign((const uint8_t*)ptr,(const uint8_t*)ptr+n);hasPending=true;return ESP_OK;}
int nvs_commit(int){++commits;if(fail==4){hasPending=false;return IO;}if(hasPending){disk=pending;exists=true;hasPending=false;if(corrupt)disk[0]^=1;}return ESP_OK;}
int main(){VerifiedEeprom119<1024> e;assert(e.begin(1024)&&e.dirty()&&e.read(0)==255&&writes==0);uint32_t val=0x12345678;e.put(0,val);assert(e.commit()&&disk.size()==1024&&writes==1);assert(e.commit()&&writes==1&&commits==1);e.put(0,val);assert(!e.dirty());VerifiedEeprom119<1024> re;assert(re.begin(1024)&&!re.dirty());uint32_t got=0;re.get(0,got);assert(got==val);auto old=disk;re.write(20,1);fail=3;assert(!re.commit()&&re.error()==NO_SPACE&&disk==old&&re.dirty());fail=4;assert(!re.commit()&&re.error()==IO&&disk==old);fail=0;assert(re.commit()&&disk[20]==1);re.write(20,2);corrupt=true;assert(!re.commit()&&re.error()==ESP_FAIL&&re.dirty());corrupt=false;assert(re.commit()&&disk[20]==2);re.write(20,3);missingReadback=true;assert(!re.commit()&&re.readbackBlocked()&&re.dirty());int afterMissing=writes;assert(!re.commit()&&writes==afterMissing);missingReadback=false;VerifiedEeprom119<1024> again;assert(again.begin(1024)&&!again.readbackBlocked());disk.resize(512);VerifiedEeprom119<1024> legacy;assert(legacy.begin(1024)&&legacy.dirty()&&legacy.read(512)==255);assert(legacy.commit()&&disk.size()==1024&&disk[512]==255);disk.resize(2048);auto preserved=disk;VerifiedEeprom119<1024> large;assert(!large.begin(1024)&&large.error()==ESP_ERR_INVALID_SIZE&&disk==preserved);fail=1;assert(!large.begin(1024)&&large.error()==IO);fail=2;assert(!large.begin(1024)&&large.error()==IO);fail=0;assert(large.read(-1)==255);}
''');exe=p/'run';subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-fsanitize=undefined','-I',str(p),'-I',str(root),str(p/'main.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('PASS: existing 1024-byte NVS schema, blank, legacy extension, no-op writes, no-space/IO/commit/corruption failures, oversized preservation, reboot readback (mock NVS)')
