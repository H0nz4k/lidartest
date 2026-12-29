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

constexpr bool turn(char mode,unsigned expected,bool left,uint32_t now){
    UsbHold h;
    Jog j;
    j.tick(now,false,false);
    j.tick(now+250,false,false);
    now+=300;
    for(unsigned ms=0;ms<13500;ms++){
        bool fresh=false;
        if(ms%35==0){
            h.feed(now,'J');h.feed(now,'O');h.feed(now,'G');h.feed(now,mode);
            fresh=h.feed(now,'\n');
        }
        auto a=j.tick(now,h.active(now),fresh,h.mode);
        if(a==Jog::Enable && (ms<1500 || j.target!=expected || j.left()!=left))return false;
        if(a==Jog::Disable){
            return j.count==expected && j.phase==Jog::Locked &&
                j.tick(now+50,true,true,mode)==Jog::Idle;
        }
        now++;
    }
    return false;
}
static_assert(turn('2',800,true,0),"left quarter");
static_assert(turn('3',800,false,0),"right quarter");
static_assert(turn('4',1600,true,UINT32_MAX-4000),"left half with wrap");
static_assert(turn('5',1600,false,0),"right half");
constexpr bool interruptTurn(){
    Jog j;
    j.tick(0,false,false);j.tick(250,false,false);
    j.tick(300,true,true,'5');
    if(j.tick(1800,true,true,'5')!=Jog::Enable)return false;
    if(j.tick(1820,true,true,'5')!=Jog::Pulse)return false;
    Jog other=j;
    if(other.tick(1821,true,true,'4')!=Jog::Disable)return false;
    if(j.tick(1821,false,false,'5')!=Jog::Disable || j.count!=1)return false;
    UsbHold h;
    for(char c:"JOG5\n")if(c)h.feed(0,c);
    if(!h.active(1) || h.mode!='5')return false;
    for(char c:"JOG2\n")if(c)h.feed(2,c);
    return !h.active(3);
}
static_assert(interruptTurn(),"release and reversal");
