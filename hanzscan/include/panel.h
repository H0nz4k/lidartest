#pragma once
#include <cstdint>

namespace hanzscan {
// No press on boot or after holding down; only a debounced new press.
class PanelButton {
    bool raw = false, stable = false;
    uint32_t changedAt = 0;
public:
    static constexpr uint32_t DEBOUNCE_MS = 30;
    void begin(bool pressed, uint32_t now) { raw = stable = pressed; changedAt = now; }
    bool update(bool pressed, uint32_t now) {
        if (pressed != raw) { raw = pressed; changedAt = now; }
        if (raw != stable && now - changedAt >= DEBOUNCE_MS) {
            stable = raw;
            return stable;
        }
        return false;
    }
};

// The physical START must be explicitly armed by the browser and refreshed
// while an AP client is connected. STOP never depends on this lease.
class ButtonArm {
    uint32_t token = 0, refreshedAt = 0;
public:
    static constexpr uint32_t LEASE_MS = 2500;
    uint32_t current(uint32_t now, bool connected) const {
        return connected && token && now - refreshedAt < LEASE_MS ? token : 0;
    }
    bool open(uint32_t id, uint32_t now, bool connected) {
        if (!id || !connected || current(now, connected)) return false;
        token = id; refreshedAt = now; return true;
    }
    bool renew(uint32_t id, uint32_t now, bool connected) {
        if (!id || current(now, connected) != id) return false;
        refreshedAt = now; return true;
    }
    bool cancel(uint32_t id) {
        if (!id || token != id) return false;
        clear(); return true;
    }
    uint32_t consume(uint32_t now, bool connected) {
        const auto id = current(now, connected); clear(); return id;
    }
    void clear() { token = 0; }
};

struct Rgb { uint8_t r, g, b; };
enum class PanelState { Boot, Fault, Scanning, Done, Locked, Armed, Waiting, Connected };
inline PanelState panelState(bool fault, bool limits, bool active, bool done,
                              bool motion, bool armed, bool connected) {
    if (fault || !limits) return PanelState::Fault;
    if (active) return PanelState::Scanning;
    if (done) return PanelState::Done;
    if (!motion) return PanelState::Locked;
    if (armed) return PanelState::Armed;
    return connected ? PanelState::Connected : PanelState::Waiting;
}
inline Rgb panelColor(PanelState state, uint32_t now) {
    switch (state) {
        case PanelState::Boot: return {20,20,20};
        case PanelState::Fault: return {32,0,0};
        case PanelState::Scanning: {
            unsigned phase = now % 1000;
            unsigned level = 6 + (phase <= 500 ? phase : 1000-phase)*26/500;
            return {uint8_t(level),uint8_t(level/3),0};
        }
        case PanelState::Done: return now%800 < 400 ? Rgb{0,32,0} : Rgb{0,0,0};
        case PanelState::Locked: return now%1400 < 700 ? Rgb{12,12,12} : Rgb{0,0,0};
        case PanelState::Armed: return {0,32,0};
        case PanelState::Waiting: return now%1000 < 500 ? Rgb{0,0,28} : Rgb{0,0,0};
        default: return {0,0,24};
    }
}
}
