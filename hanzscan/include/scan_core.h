#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace hanzscan {
struct Point { uint16_t angle, mm; uint8_t intensity; };
inline uint16_t u16(const uint8_t* p) { return uint16_t(p[0]) | (uint16_t(p[1]) << 8); }
inline uint8_t crc8(const uint8_t* p, size_t n) {
    uint8_t crc = 0;
    for (size_t i = 0; i < n; ++i) {
        crc ^= p[i];
        for (int j = 0; j < 8; ++j) crc = uint8_t((crc << 1) ^ ((crc & 0x80) ? 0x4d : 0));
    }
    return crc;
}
struct Frame {
    uint16_t speed;
    Point points[12];
};
class Decoder {
    uint8_t buf[47]{};
    size_t n = 0;
    void resync() {
        size_t i = 1;
        while (i + 1 < n && !(buf[i] == 0x54 && buf[i+1] == 0x2c)) ++i;
        if (i + 1 == n) i = buf[n-1] == 0x54 ? n-1 : n;
        std::memmove(buf, buf+i, n-i);
        n -= i;
    }
public:
    uint32_t good = 0, bad = 0;
    bool feed(uint8_t b, Frame& out) {
        if (!n && b != 0x54) return false;
        if (n == 1 && b != 0x2c) { n = b == 0x54 ? 1 : 0; return false; }
        buf[n++] = b;
        if (n < sizeof(buf)) return false;
        const uint16_t start = u16(buf+4), end = u16(buf+42);
        if (crc8(buf,46) != buf[46] || start >= 36000 || end >= 36000) {
            ++bad; resync(); return false;
        }
        n = 0; ++good;
        out.speed = u16(buf+2);
        unsigned span = (unsigned(end)+36000-start)%36000;
        for (unsigned i=0; i<12; ++i) {
            unsigned a = (start + (span*i+5)/11)%36000;
            out.points[i] = {uint16_t(a), u16(buf+6+i*3), buf[8+i*3]};
        }
        return true;
    }
};
class Revolution {
    bool havePrev = false, started = false;
    uint16_t prev = 0;
public:
    static constexpr size_t CAPACITY = 1024;
    Point points[CAPACITY]{};
    size_t count = 0;
    bool done = false, overflow = false;
    void reset() { havePrev = started = done = overflow = false; count = 0; }
    void feed(const Point& p) {
        if (done || overflow) return;
        bool wrap = havePrev && prev > 30000 && p.angle < 6000;
        prev = p.angle; havePrev = true;
        if (wrap) {
            if (started) { done = true; return; }
            started = true;
        }
        if (started && p.mm) {
            if (count == CAPACITY) { overflow = true; return; }
            points[count++] = p;
        }
    }
};
// Round each absolute target, avoiding cumulative angular rounding drift.
inline long targetSteps(unsigned slice, unsigned incrementDeg, unsigned arcDeg, long stepsPerRev) {
    unsigned angle = slice*incrementDeg;
    if (angle > arcDeg) angle = arcDeg;
    return (long(angle)*stepsPerRev+180)/360;
}
}
