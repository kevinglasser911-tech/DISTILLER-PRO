#pragma once
#include <atomic>
#include <stdint.h>
#include <cmath>
// A single owner for outbound networking and local firmware writes.
enum NetOwner117 : uint8_t { NET_NONE117, NET_HA117, NET_TG117, NET_OTA117, NET_LOCAL117 };
class NetGate117 {
 std::atomic<uint32_t> owner_{NET_NONE117};
public:
 bool acquire(NetOwner117 who){uint32_t expected=NET_NONE117;return who!=NET_NONE117&&owner_.compare_exchange_strong(expected,who);}
 void release(NetOwner117 who){uint32_t expected=who;owner_.compare_exchange_strong(expected,NET_NONE117);}
 uint8_t owner()const{return (uint8_t)owner_.load();}
};
struct NetLease117 {NetGate117& gate;NetOwner117 who;bool held;NetLease117(NetGate117& g,NetOwner117 w):gate(g),who(w),held(g.acquire(w)){} void release(){if(held){gate.release(who);held=false;}}~NetLease117(){release();}NetLease117(const NetLease117&)=delete;};
// Explicit recovery state avoids a sentinel collision at millis() rollover.
struct RamPolicy117 {
 bool limited=false,recovering=false;
 uint32_t recoveredAt=0,entries=0;
 void tick(uint32_t now,uint32_t free,uint32_t block){
  if(free<45000||block<16000){
   if(!limited&&entries!=UINT32_MAX)++entries;
   limited=true;recovering=false;recoveredAt=0;
  }else if(limited){
   if(free>=60000&&block>=24000){
    if(!recovering){recovering=true;recoveredAt=now;}
    else if(uint32_t(now-recoveredAt)>=15000UL){limited=false;recovering=false;recoveredAt=0;}
   }else{recovering=false;recoveredAt=0;}
  }
 }
};
// Trend, not proof of a leak. Sample only quiescent network periods.
// Never restart or disable local monitoring because of this diagnostic.
struct HeapTrend133 {
 uint32_t last=0,baseline=0;
 uint8_t warmup=0,lowSamples=0;
 bool sampled=false,warning=false;
 void tick(uint32_t now,uint32_t free,bool idle){
  if(!idle||(sampled&&uint32_t(now-last)<60000UL))return;
  sampled=true;last=now;
  if(warmup<5){if(!warmup||free<baseline)baseline=free;++warmup;return;}
  if(baseline>free&&baseline-free>=12000UL){
   if(lowSamples<10)++lowSamples;
   if(lowSamples>=10)warning=true;
  }else{
   lowSamples=0;warning=false;
  }
 }
};
// Confirm large upward jumps, but do not delay critical battery readings.
static uint8_t batteryVotes117(int delta,bool critical){if(critical)return 1;if(delta<=-5)return 2;if(delta>=5)return 3;return 2;}
