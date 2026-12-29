#pragma once
#include <stdint.h>

// Require a stable release after reset or a completed jog. Never catch up
// missed pulses after a stall.
struct Jog {
    enum Action { Idle, Enable, Pulse, Disable };
    enum Phase { Locked, Released, Ready, Holding, Moving } phase = Locked;
    uint32_t since = 0, last = 0;
    unsigned count = 0, target = 20;
    char mode = '1';
    constexpr bool left() const { return mode=='2' || mode=='4'; }
    constexpr unsigned interval() const {
        return target==20?20:count<56?20-count/4:target-count<=56?20-(target-count-1)/4:6;
    }

#if __cplusplus >= 201402L
    constexpr
#endif
    Action tick(uint32_t now, bool pressed, bool fresh, char requested='1') {
        if (!pressed) {
            bool wasMoving = phase == Moving;
            if (phase == Released && now - since >= 250) phase = Ready;
            if (phase != Released && phase != Ready) {
                phase = Released;
                since = now;
            }
            return wasMoving ? Disable : Idle;
        }
        if (phase == Released) phase = Locked;
        if (phase == Ready) {
            if(requested<'1' || requested>'5'){phase=Locked;return Idle;}
            mode=requested;
            target=mode=='1'?20:mode<='3'?800:1600;
            count=0;
            phase = Holding;
            since = now;
        }
        if ((phase==Holding || phase==Moving) && mode!=requested){
            bool moving=phase==Moving;
            phase=Locked;
            return moving?Disable:Idle;
        }
        if (phase == Holding && fresh && now - since >= 1500) {
            phase = Moving;
            since = last = now;
            count = 0;
            return Enable;
        }
        if (phase != Moving) return Idle;
        if (now - since >= (target==20?600u:target*10u+1000u) || now - last >= 60 || count >= target) {
            phase = Locked;
            return Disable;
        }
        if (now - last < interval()) return Idle;
        last = now;
        ++count;
        return Pulse;
    }
};

struct UsbHold {
    uint32_t last = 0;
    unsigned pos = 0;
    bool held = false;
    char mode='1', pending='1';
#if __cplusplus >= 201402L
    constexpr
#endif
    bool feed(uint32_t now, int c) {
        // Only a complete JOG1..JOG5 line renews the lease. STOP or any
        // unexpected byte cancels it. Never revive an expired press.
        if(pos==3 && c>='1' && c<='5' && (!held || c==mode)){
            pending=char(c);
            ++pos;
            return false;
        }
        if (pos==3 || c != "JOG1\n"[pos]) {
            pos = 0;
            held = false;
            return false;
        }
        if (++pos != 5) return false;
        pos = 0;
        last = now;
        mode = pending;
        held = true;
        return true;
    }
#if __cplusplus >= 201402L
    constexpr
#endif
    bool active(uint32_t now) {
        if (held && now-last>=120) {
            held = false;
            pos = 0;
        }
        return held;
    }
};
