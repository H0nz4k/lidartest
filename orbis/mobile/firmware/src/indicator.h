#pragma once
#include <stdint.h>

// USB status bytes have no overlap with ASCII motion commands.
struct Indicator {
    enum State : uint8_t { Ready=0xa0, Scan, Saved, Partial, Error };
    static constexpr uint32_t White=0x080808, Orange=0x381100, Cyan=0x002828;
    uint32_t last=0, edge=0;
    State state=Ready;
    uint32_t testStart=0;
    unsigned channel=0;
#if __cplusplus >= 201402L
    constexpr
#endif
    void test(uint32_t now,bool idle){
        if(!idle || channel || state==Scan || state==Error || state==Partial)return;
        testStart=now;channel=1;flash=false;
    }
    bool online=false, flash=false, seen=false;

#if __cplusplus >= 201402L
    constexpr
#endif
    void link(bool connected,uint32_t now){
        if(connected==online)return;
        online=connected;
        flash=state==Ready && (!seen || now-edge>=2000);
        if(flash){edge=now;seen=true;}
    }
#if __cplusplus >= 201402L
    constexpr
#endif
    void update(uint8_t b,uint32_t now){
        if(b<Ready || b>Error)return;
        state=State(b);
        last=now;
        link(true,now);
        if(state!=Ready)flash=false;
    }
#if __cplusplus >= 201402L
    constexpr
#endif
    uint32_t color(uint32_t now,bool fault){
        if(online && now-last>=3000){
            if(state==Scan)state=Partial;
            link(false,now);
        }
        uint32_t t=now-edge;
        if(t>=500 || fault)flash=false;
        if(fault || state==Error || state==Partial || state==Scan || now-testStart>=3600)channel=0;
        if(channel){
            channel=1+(now-testStart)/1200;
            return 0x40u<<((3-channel)*8);
        }
        if(fault || state==Error){
            uint32_t p=now%1400;
            return p<100 || (p>=200 && p<300)?0x500000:0;
        }
        if(state==Partial)return Orange;
        if(state==Saved)return 0x003000;
        if(state==Scan){
            uint32_t p=now%1200;
            return 5+(p<600?p:1200-p)/8;
        }
        if(flash && online && t<160)return Cyan;
        if(flash && !online)return t<110 || (t>=240 && t<350)?Orange:0;
        return online?White:0;
    }
};
