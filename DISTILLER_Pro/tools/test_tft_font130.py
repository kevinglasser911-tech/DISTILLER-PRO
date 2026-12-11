from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
code=r'''
#include "tft_font130.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
int main(){
 unsigned checks=0;
 for(unsigned model=0;model<2;model++)for(unsigned layout=0;layout<3;layout++)for(unsigned count=1;count<=3;count++)for(unsigned len=2;len<=6;len++){
  auto small=tftLayoutScale130(model,layout,count,1,len),normal=tftLayoutScale130(model,layout,count,0,len),large=tftLayoutScale130(model,layout,count,2,len);
  assert(small.y<=normal.y&&normal.y<=large.y&&large.x<=large.y);
  int h=model?86/count:layout==2?(150-(count-1)*6)/count:46;
  int width=model?(count==1?148:80):layout==2?(count==1?282:156):layout==1?145:count==1?280:count==2?132:84;
  int height=model?(count==1?h-37:h-2):layout==2?(count==1?95:h-5):layout==1?h-15:70;
  for(auto a:{small,normal,large}){assert(a.x*6*len<=width&&a.y*8<=height);checks++;}
 }
 auto a=tftLayoutScale130(false,0,2,2,5);
 assert(a.x==4&&a.y==5);
 printf("PASS: %u geometry cases; shared X/Y scale on both TFT models\n",checks);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(code);exe=Path(d)/'test';subprocess.run(['g++','-std=c++11','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
s=(root/'DISTILLER_Pro.ino').read_text()
assert 'if(fontChanged || shownState[i]!=st' in s
assert 'setTextSize(scale.x,scale.y)' in s
assert 'refreshTftScale130();for' in s
assert '"78%%"' in s and '"78%"' in s
