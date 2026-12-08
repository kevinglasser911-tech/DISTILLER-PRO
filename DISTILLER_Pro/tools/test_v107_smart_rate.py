#!/usr/bin/env python3
"""Native tests for actual streaming splitter, wait policy and smart monitor."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'online_ota.h').read_text(); rate=s[s.index('static uint32_t onlineWaitMs'):s.index('static uint32_t onlineWaitLeft')]
code=r'''#include <cassert>
#include <string>
#include <vector>
#include <cstdio>
#include "online_array107.h"
#include "smart107.h"
'''+rate+r'''
static bool scan(const std::string& input,std::vector<std::string>& items){OnlineArray107 a;for(char c:input){int n=a.push(c);if(n<0)return false;if(n==1)items.emplace_back(a.object());}return a.done();}
int main(){
 std::vector<std::string> items;assert(scan(R"JSON( [ {"body":"a } [ \\"","nested":[{"k":1}]}, {"tag":"v1.0.7"} ] )JSON",items)==false); // malformed string
 items.clear();assert(scan(R"JSON([{"body":"a } [ \" ok \\ end","nested":[{"k":1}]},{"tag":"v1.0.7"}])JSON",items));assert(items.size()==2);assert(items[1]==R"({"tag":"v1.0.7"})");
 items.clear();assert(scan("[]",items)&&items.empty());assert(!scan("[{},]",items));assert(!scan("[{}{}]",items));assert(!scan("[{}",items));assert(!scan("[]x",items));assert(!scan("{\"a\":1}",items));assert(scan("[{\"body\":\""+std::string(33000,'a')+"\"}]",items));assert(items.back()==R"({"body":""})");assert(!scan("[{\"other\":\""+std::string(33000,'a')+"\"}]",items));
 assert(onlineWaitMs(true,200,0,0,59,1800000000)==60000);assert(onlineWaitMs(false,500,0,0,-1,1800000000)==300000);assert(onlineWaitMs(false,429,120,0,-1,1800000000)==120000);assert(onlineWaitMs(false,403,0,1800000120,0,1800000000)==122000);assert(onlineWaitMs(false,403,0,0,-1,1800000000)==3600000);assert(onlineWaitMs(true,200,0,1800000120,0,1800000000)==122000);assert(onlineWaitMs(false,429,0,0,-1,0)==3600000);
 Smart107Channel a;for(uint32_t t=1000;t<=310000;t+=1000)a.tick(t,true,20.0f);assert(a.mature(310000)&&a.span()==0&&a.bad()==0);a.tick(311000,false,NAN);a.tick(312000,false,NAN);assert(a.bad()==2&&a.episodes()==1);a.tick(313000,true,20);a.tick(314000,false,NAN);assert(a.episodes()==2);a.tick(315000,true,20);a.tick(316000,true,25);a.tick(317000,true,20);assert(a.jumps()==2);a.tick(700000,true,20);assert(a.episodes()==0&&a.jumps()==0&&!a.mature(700000));a.reset();assert(a.bad()==0&&!a.mature(0));
 Smart107Channel wrap;wrap.tick(UINT32_MAX-1000,true,20);wrap.tick(100,true,25);assert(wrap.jumps()==1);
 puts("PASS: streaming boundaries, malformed/oversize responses, HTTP retry/reset, smart windows/episodes/jumps/wraparound");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(code);exe=Path(d)/'test';subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'releases?per_page=8' in s and 'per_page=1&page=' not in s
assert 'if(action=="check"&&onlineWaitLeft())' in s
assert 'noteTag==r.tag' in s
assert 'p.putUInt("rateUntil"' in s
print('PASS: request count policy, cached manual check, selected notes and stored rate deadline (source checks)')
