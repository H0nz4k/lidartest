#include "../firmware/src/indicator.h"
constexpr bool checkLight(uint32_t t){
    Indicator s;
    if(s.color(t,false))return false;
    s.update(0xa0,t);
    if(s.color(t,false)!=Indicator::Cyan || s.color(t+180,false)!=Indicator::White)return false;
    s.link(false,t+190);
    s.link(true,t+200);
    if(s.color(t+200,false)!=Indicator::White)return false;
    s.update(0xa1,t+300);
    if(!s.color(t+301,false) || s.color(t+301,false)>80)return false;
    if(s.color(t+3600,false)!=Indicator::Orange)return false;
    s.update(0xa2,t+3700);
    if(s.color(t+3701,false)!=0x003000)return false;
    s.update(0xa3,t+3800);
    s.link(false,t+3900);
    if(s.color(t+3901,false)!=Indicator::Orange)return false;
    s.update(0xa0,t+4000);
    s.update('J',t+4200);
    if(s.color(t+7000,false)!=Indicator::Orange || s.color(t+7160,false)!=0 ||
       s.color(t+7260,false)!=Indicator::Orange || s.color(t+9000,false)!=0)return false;
    return true;
}
constexpr bool priority(){
    Indicator s;
    s.update(0xa2,0);
    if(s.color(10,true)!=0x500000 || s.color(150,true) || s.color(205,true)!=0x500000)return false;
    s.update(0xa4,300);
    return s.color(1400,false)==0x500000 && !s.color(1800,false);
}
static_assert(checkLight(0) && checkLight(0xffffff00u) && priority(),"LED timing and priority");

constexpr bool checkChannels(uint32_t t){
    Indicator s;
    s.update(Indicator::Ready,t);
    s.test(t,false);
    if(s.channel)return false;
    s.test(t,true);
    if(s.color(t,false)!=0x400000 || s.color(t+1200,false)!=0x004000 ||
       s.color(t+2400,false)!=0x000040)return false;
    s.update(Indicator::Ready,t+2900);
    if(s.color(t+3600,false)!=Indicator::White || s.channel)return false;
    s.test(t+3700,true);s.color(t+3750,true);
    if(s.channel)return false;
    s.update(Indicator::Scan,t+3800);s.test(t+3900,true);
    return !s.channel;
}
static_assert(checkChannels(0) && checkChannels(UINT32_MAX-900),"RGB sequence, expiry, priority");
