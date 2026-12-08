#!/usr/bin/env python3
"""Exercise the actual compact-ring reader, storage inspectors and writers with a mock LittleFS."""
from pathlib import Path
import subprocess, tempfile
r=Path(__file__).resolve().parents[1]
rel=(r/'reliability.h').read_text(); arc=(r/'smart256.h').read_text()
# Compile the actual implementations, excluding only board-specific FS mount and other features.
h=rel[rel.index('static uint32_t crc255'):rel.index('static bool maintenanceAllowed')]
# Retain the restore body, replace hardware-specific filesystem init with a mock mounted filesystem.
a=h.index(' const esp_partition_t* part='); b=h.index(' HistoryCheckpoint a={},b={};')
h=h[:a]+' historyMounted=true;\n'+h[b:];h=h[:h.index('static void historyTick')]
a=arc[arc.index('struct Archive256'):arc.index('static void archiveTick256')]
code=r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <string>
#include <map>
#include <vector>
#include <cstdio>
#include "ring_migrate121.h"
using std::size_t;
struct HistoryPoint{uint32_t seconds;int16_t t1,t2,t3;};
struct EventItem{uint32_t seconds,epoch,boot;char text[160];uint8_t level;};
struct ProcessRecord{uint32_t startedAt,duration;uint8_t mode;float peak1,peak2,peak3;};
struct RunRecord{uint32_t startedAt,duration;float peak1,peak2,peak3;};
constexpr uint16_t HISTORY_CAPACITY=121;constexpr uint8_t EVENT_CAPACITY=40,PROCESS_ARCHIVE_CAPACITY=8,RUN_ARCHIVE_CAPACITY=4;
HistoryPoint historyData[HISTORY_CAPACITY];EventItem eventData[EVENT_CAPACITY];ProcessRecord processArchive[8];RunRecord runArchive[4];
uint16_t historyHead=0,historyCount=0;uint8_t eventHead=0,eventCount=0,processArchiveHead=0,processArchiveCount=0,runArchiveHead=0,runArchiveCount=0;
bool historyMounted=false,historyRestored=false,historyWriteFailed=false,archiveFailed256=false,runArchiveActive=false;
uint32_t historySeq=0,historySavedAt=0,historyWriteMs=0,historyClockOffset=0,archiveSeq256=0,eventRevision=0;
uint32_t millis(){return 50;}uint32_t historyClockSeconds(){return 100000;}void addWebEvent(const char*,int){}
struct File{std::vector<uint8_t>* data=nullptr;size_t pos=0;operator bool()const{return data;}size_t size(){return data?data->size():0;}bool seek(size_t at){if(!data||at>size())return false;pos=at;return true;}size_t read(uint8_t* out,size_t n){if(!data)return 0;size_t got=std::min(n,size()-pos);memcpy(out,data->data()+pos,got);pos+=got;return got;}size_t write(uint8_t* in,size_t n){if(!data)return 0;if(pos+n>size())data->resize(pos+n);memcpy(data->data()+pos,in,n);pos+=n;return n;}bool available(){return data&&pos<size();}void flush(){}void close(){} };
struct MockFS{std::map<std::string,std::vector<uint8_t>> files;bool exists(const char* name){return files.count(name);}File open(const char* name,const char* mode){if(*mode=='w'){files[name].clear();return File{&files[name],0};}return exists(name)?File{&files[name],0}:File{};}} LittleFS;
'''+h+a+r'''
template<class H,class T> void legacy(const char* path,H head,T* data,size_t n,const void* extra=nullptr,size_t more=0){head.crc=0;uint32_t crc=crc255(~0U,&head,sizeof(head));crc=crc255(crc,data,n*sizeof(T));if(more)crc=crc255(crc,extra,more);head.crc=~crc;auto f=LittleFS.open(path,"w");f.write((uint8_t*)&head,sizeof(head));f.write((uint8_t*)data,n*sizeof(T));if(more)f.write((uint8_t*)extra,more);}
int main(){
 static_assert(sizeof(HistoryPoint)==12,"");static_assert(sizeof(EventItem)==176,"");
 HistoryPoint old[1442]={};for(unsigned i=0;i<721;i++)old[i].seconds=i+10000;
 HistoryCheckpoint hc{0x44504835UL,7,100000,0,20,721,3,200};legacy(histPaths[0],hc,old,1442);
 historyInit();assert(historyRestored&&historyCount==121&&historyHead==0&&historySeq==7);for(unsigned i=0;i<121;i++)assert(historyData[i].seconds==10000+(20+721-121+i)%721);assert(historySave());assert(historySeq==8&&LittleFS.files[histPaths[1]].size()==sizeof(hc)+sizeof(historyData));
 historyInit();assert(historyCount==121&&historySeq==8);LittleFS.files[histPaths[1]].back()^=1;historyInit();assert(historySeq==7);
 EventItem oldEvents[100]={};for(unsigned i=0;i<100;i++){oldEvents[i].seconds=i;snprintf(oldEvents[i].text,160,"event %u",i);}
 uint8_t extra[sizeof(processArchive)+sizeof(runArchive)]={};ProcessRecord p={42,99,1,1,2,3};memcpy(extra,&p,sizeof(p));RunRecord run={43,99,1,2,3};memcpy(extra+sizeof(processArchive),&run,sizeof(run));
 Archive256 ac{0x44504136UL,10,0,5,100,1,1,1,1,0,0};legacy(archivePaths256[0],ac,oldEvents,100,extra,sizeof(extra));archiveInit256();assert(eventCount==40&&eventHead==0&&archiveSeq256==10);for(unsigned i=0;i<40;i++)assert(eventData[i].seconds==(5+100-40+i)%100);assert(processArchive[0].startedAt==42&&runArchive[0].duration==99);assert(archiveSave256());assert(LittleFS.files[archivePaths256[1]].size()==sizeof(ac)+sizeof(eventData)+sizeof(extra));archiveInit256();assert(eventCount==40&&archiveSeq256==11);LittleFS.files[archivePaths256[1]].back()^=1;archiveInit256();assert(archiveSeq256==10);
 // Partial ring and truncated reads: retain only the last records and never report a partial restore as success.
 EventItem dst[40]={};uint16_t count=0;auto f=LittleFS.open(archivePaths256[0],"r");assert(ringRead121(f,sizeof(ac),100,12,12,dst,40,count)&&count==12);assert(!ringRead121(f,100000,100,12,12,dst,40,count)&&count==0);
 puts("PASS: old/new CRC, wrapped rings, recent records, archive offsets, compact writes and corrupt-slot fallback");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(code);exe=p.with_suffix('');subprocess.run(['g++','-std=c++14','-I',str(r),'-fsanitize=undefined',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
