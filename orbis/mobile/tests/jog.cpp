#include "../firmware/src/jog.h"

constexpr bool checkJog(uint32_t t) {
    Jog j;
    if (j.tick(t,true,true)!=Jog::Idle || j.tick(t+2000,true,true)!=Jog::Idle) return false;
    j.tick(t+2010,false,false);
    j.tick(t+2260,false,false);
    j.tick(t+2270,true,true);
    if (j.tick(t+3770,true,false) != Jog::Idle || j.tick(t+3770,true,true) != Jog::Enable) return false; // fresh packet required

    if (j.tick(t+3790,true,true)!=Jog::Pulse || j.tick(t+3791,false,false)!=Jog::Disable) return false;
    j.tick(t+4100,false,false);
    j.tick(t+4110,true,true);
    if (j.tick(t+5610,true,true)!=Jog::Enable) return false;
    for (unsigned i=1;i<=400;i++)
        if (j.tick(t+5610+i,true,true)!=(i%20==0?Jog::Pulse:Jog::Idle)) return false;
    if (j.count!=20 || j.tick(t+6011,true,true)!=Jog::Disable || j.tick(t+9000,true,true)!=Jog::Idle) return false;
    j.tick(t+9010,false,false);
    j.tick(t+9300,false,false);
    j.tick(t+9310,true,true);
    if (j.tick(t+10810,true,true)!=Jog::Enable) return false;
    return j.tick(t+10910,true,true)==Jog::Disable;
}
static_assert(checkJog(0), "hold, release, pulse limit and stall");
static_assert(checkJog(UINT32_MAX-5800), "timer wrap");

constexpr bool checkUsb(){
    UsbHold h;
    for (char c : "JOG1") if (c && h.feed(100,c)) return false;
    if (h.active(100) || !h.feed(100,'\n') || !h.active(219) || h.active(220)) return false;
    for (char c : "JOG1\n") if (c) h.feed(300,c);
    if (!h.active(301)) return false;
    h.feed(302,'S');
    return !h.active(302);
}
static_assert(checkUsb(),"USB framing, expiry and cancellation");
