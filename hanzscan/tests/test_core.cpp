#include "scan_core.h"
#include <cassert>
#include <cmath>
#include <iostream>
using namespace hanzscan;
// Real 47 byte frame from original tools/test_decoder.py (ETA, 2026-11-12).
static const uint8_t fixture[] = {
  0x54,0x2c,0x78,0x0e,0xc2,0x47,0x62,0x02,0xe5,0x63,0x02,0xe3,0x68,0x02,0xe5,0x6e,
  0x02,0xe3,0x74,0x02,0xe2,0x7b,0x02,0xe6,0x84,0x02,0xe2,0x8d,0x02,0xe4,0x97,0x02,
  0xe3,0xe4,0x01,0xe3,0xd2,0x01,0xe8,0xc1,0x01,0xe8,0xc9,0x4e,0x52,0x11,0x0e};
int main(){
    static_assert(sizeof(fixture)==47);
    assert(crc8(fixture,46)==fixture[46]);
    Decoder d; Frame f{};
    assert(!d.feed(0x54,f)); assert(!d.feed(0x00,f));
    for(auto b:fixture)d.feed(b,f);
    assert(d.good==1 && d.bad==0);
    assert(f.speed==3704 && f.points[0].angle==18370 && f.points[0].mm==610 && f.points[0].intensity==229);
    assert(f.points[11].angle==20169);
    for(size_t i=0;i<sizeof fixture;i++)d.feed(fixture[i]^(i==12?1:0),f);
    assert(d.bad==1 && d.good==1);
    // A corrupted partial header followed immediately by a real packet resynchronises.
    d.feed(0x54,f);d.feed(0x2c,f);d.feed(0xff,f);
    for(auto b:fixture)d.feed(b,f);
    assert(d.good==2);
    Revolution r;r.reset();
    r.feed({1000,9,1});r.feed({35000,12,1});assert(r.count==0);
    r.feed({0,100,2});r.feed({100,0,2});r.feed({35000,200,3});r.feed({0,300,4});
    assert(r.done&&r.count==2&&r.points[0].mm==100&&r.points[1].mm==200);
    r.reset();r.feed({35000,1,1});r.feed({0,1,1});
    for(size_t i=0;i<Revolution::CAPACITY;i++)r.feed({1000,123,1});
    assert(r.overflow&&r.count==Revolution::CAPACITY);
    assert(targetSteps(0,2,180,3200)==0);
    assert(targetSteps(90,2,180,3200)==1600);
    assert(targetSteps(4,3,10,3600)==100);
    std::cout<<"PASS: CRC fixture, resync, full revolution, bounded buffer, absolute step targets\n";
}
