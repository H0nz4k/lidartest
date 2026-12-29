#include "../firmware/src/jog.h"

constexpr bool checkJog(uint32_t t) {
    Jog j;
    if (j.tick(t,true)!=Jog::Idle || j.tick(t+2000,true)!=Jog::Idle) return false;
    j.tick(t+2010,false);
    j.tick(t+2260,false);
    j.tick(t+2270,true);
    if (j.tick(t+3769,true)!=Jog::Idle || j.tick(t+3770,true)!=Jog::Enable) return false;
    if (j.tick(t+3790,true)!=Jog::Pulse || j.tick(t+3791,false)!=Jog::Disable) return false;
    j.tick(t+4100,false);
    j.tick(t+4110,true);
    if (j.tick(t+5610,true)!=Jog::Enable) return false;
    for (unsigned i=1;i<=400;i++)
        if (j.tick(t+5610+i,true)!=(i%20==0?Jog::Pulse:Jog::Idle)) return false;
    if (j.count!=20 || j.tick(t+6011,true)!=Jog::Disable || j.tick(t+9000,true)!=Jog::Idle) return false;
    j.tick(t+9010,false);
    j.tick(t+9300,false);
    j.tick(t+9310,true);
    if (j.tick(t+10810,true)!=Jog::Enable) return false;
    return j.tick(t+10910,true)==Jog::Disable;
}
static_assert(checkJog(0), "hold, release, pulse limit and stall");
static_assert(checkJog(UINT32_MAX-5800), "timer wrap");
