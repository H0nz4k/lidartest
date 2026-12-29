#pragma once
#include <stdint.h>

// Require a stable release after reset or a completed jog. Never catch up
// missed pulses after a stall. BOOT is sampled locally, independent of USB.
struct Jog {
    enum Action { Idle, Enable, Pulse, Disable };
    enum Phase { Locked, Released, Ready, Holding, Moving } phase = Locked;
    uint32_t since = 0, last = 0;
    unsigned count = 0;

#if __cplusplus >= 201402L
    constexpr
#endif
    Action tick(uint32_t now, bool pressed) {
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
        if (phase == Holding && now - since >= 1500) {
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
