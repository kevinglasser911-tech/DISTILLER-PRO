#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile,re
root=Path(__file__).resolve().parents[1]
code=r'''
#include <cassert>
#include "online_repo111.h"
int main(){char out[onlineRepoCapacity];
for(auto s:{"user/project","https://github.com/user/project/","github.com/user/project"}){assert(onlineNormalizeRepo(s,out,sizeof(out)));assert(!strcmp(out,"user/project"));}
for(auto s:{"","user","/repo","user/","user/../x","user/..","user/.","https://example.com/user/repo","user/repo?x","user/repo#tag","user/a b","user/repo/releases","user/repo\\x","-user/repo"})assert(!onlineNormalizeRepo(s,out,sizeof(out)));
assert(onlineNormalizeRepo("user/Some_repo-v1.2",out,sizeof(out)));}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'repo.cpp';p.write_text('#include <initializer_list>\n'+code);exe=Path(d)/'repo';subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
s=(root/'online_ota.h').read_text();assert 'p.getString("repo",onlineDefaultRepo)' in s and 'p.putString("repo",repo)' in s
assert 'onlineSetRepo(repo);onlineClearCatalog(onlineCatalog)' in s
assert 'if(!onlineRateLimited){onlineManualNext=0' in s
assert 'webServer.arg("repo")!=onlineRepo' in s
print('PASS: repository normalization, storage and catalog invalidation checks')
