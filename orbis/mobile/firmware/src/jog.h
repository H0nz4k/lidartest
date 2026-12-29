#pragma once
#include <stdint.h>

// Require a stable release after reset or a completed jog. Never catch up
// missed pulses after a stall.
struct Jog {
    enum Action { Idle, Enable, Pulse, Disable };
    enum Phase { Locked, Released, Ready, Holding, Moving } phase = Locked;
    uint32_t since = 0, last = 0;
    unsigned count = 0;

#if __cplusplus >= 201402L
    constexpr
#endif
    Action tick(uint32_t now, bool pressed, bool fresh) {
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
            phase = Holding;
            since = now;
        }
        if (phase == Holding && fresh && now - since >= 1500) {
            phase = Moving;
            since = last = now;
            count = 0;
            return Enable;
        }
        if (phase != Moving) return Idle;
        if (now - since >= 600 || now - last >= 60 || count >= 20) {
            phase = Locked;
            return Disable;
        }
        if (now - last < 20) return Idle;
        last = now;
        ++count;
        return Pulse;
    }
};

struct UsbHold {
    uint32_t last = 0;
    unsigned pos = 0;
    bool held = false;
#if __cplusplus >= 201402L
    constexpr
#endif
    bool feed(uint32_t now, int c) {
        // Only a complete JOG1 line renews the lease. STOP or any
        // unexpected byte cancels it. Never revive an expired press.
        if (c != "JOG1\n"[pos]) {
            pos = 0;
            held = false;
            return false;
        }
        if (++pos != 5) return false;
        pos = 0;
        last = now;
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
