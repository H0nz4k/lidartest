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
enum class LidarModel { Eta, S9 };
inline const char* modelName(LidarModel model) {
    return model == LidarModel::S9 ? "360 S9" : "ETA Raggio";
}
inline uint16_t s9Checksum(const uint8_t* p) {
    // 17 little-endian words, uint32 rolling sum, folded to 15 bits.
    // Matched all 2602 complete frames from the real 2026-12-22 capture.
    uint32_t acc = 0;
    for (size_t i=0; i<34; i+=2) acc = (acc << 1) + u16(p+i);
    return uint16_t(((acc & 0x7fff) + (acc >> 15)) & 0x7fff);
}
struct Frame {
    uint16_t speed; // original wire field
    float rpm;      // ETA degrees/s ÷ 6, S9 raw / 64 (matches observed rotation)
    uint8_t count;  // ETA 12, S9 8; never iterate unused slots
    Point points[12];
};
class Decoder {
    LidarModel model;
    uint8_t buf[47]{};
    size_t n = 0;
    size_t headerLen() const { return model==LidarModel::S9 ? 4 : 2; }
    size_t frameLen() const { return model==LidarModel::S9 ? 36 : 47; }
    uint8_t headerByte(size_t i) const {
        constexpr uint8_t eta[] = {0x54,0x2c};
        constexpr uint8_t s9[] = {0x55,0xaa,0x03,0x08};
        return model==LidarModel::S9 ? s9[i] : eta[i];
    }
    void resync() {
        // Find earliest suffix matching a full or partial header.
        for (size_t i=1; i<n; ++i) {
            const size_t available = n-i;
            const size_t check = available<headerLen() ? available : headerLen();
            bool match=true;
            for (size_t j=0; j<check; ++j)
                if (buf[i+j]!=headerByte(j)) {match=false;break;}
            if (match) {std::memmove(buf,buf+i,available);n=available;return;}
        }
        n=0;
    }
    bool decodeEta(Frame& out) const {
        const uint16_t start=u16(buf+4),end=u16(buf+42);
        if (crc8(buf,46)!=buf[46] || start>=36000 || end>=36000) return false;
        out.speed=u16(buf+2);out.rpm=out.speed/6.0f;out.count=12;
        const unsigned span=(unsigned(end)+36000-start)%36000;
        for (unsigned i=0;i<out.count;++i) {
            const unsigned angle=(start+(span*i+5)/11)%36000;
            out.points[i]={uint16_t(angle),u16(buf+6+i*3),buf[8+i*3]};
        }
        return true;
    }
    bool decodeS9(Frame& out) const {
        if (s9Checksum(buf)!=u16(buf+34)) return false;
        // S9 angles are Q6 degrees with offset 0x2000 and high-bit flag.
        const int start=int(u16(buf+6)&0x7fff)-0x2000;
        const int end=int(u16(buf+32)&0x7fff)-0x2000;
        constexpr unsigned TURN=360*64;
        if (start<0 || end<0 || unsigned(start)>=TURN || unsigned(end)>=TURN) return false;
        out.speed=u16(buf+4);out.rpm=out.speed/64.0f;out.count=8;
        const unsigned span=(unsigned(end)+TURN-unsigned(start))%TURN;
        for (unsigned i=0;i<out.count;++i) {
            // Interpolate in native ticks, then round to the common 0.01° unit.
            const uint32_t ticks7=uint32_t(start)*7+span*i;
            const unsigned angle=((ticks7*100+224)/448)%36000;
            uint16_t mm=u16(buf+8+i*3);
            // 0x8000 means no return; reject other flagged high-bit readings too.
            if (mm&0x8000) mm=0;
            out.points[i]={uint16_t(angle),mm,buf[10+i*3]};
        }
        return true;
    }
public:
    uint32_t good=0,bad=0;
    explicit Decoder(LidarModel selected=LidarModel::Eta):model(selected) {}
    bool feed(uint8_t b,Frame& out) {
        if (!n && b!=headerByte(0)) return false;
        buf[n++]=b;
        if (n<=headerLen() && b!=headerByte(n-1)) {resync();return false;}
        if (n<frameLen()) return false;
        const bool ok=model==LidarModel::S9 ? decodeS9(out) : decodeEta(out);
        if (!ok) {++bad;resync();return false;}
        n=0;++good;return true;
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
