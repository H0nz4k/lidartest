#include "scan_core.h"
#include "panel.h"
#include <cassert>
#include <cmath>
#include <iostream>
using namespace hanzscan;
// Real 47 byte frame from original tools/test_decoder.py (ETA, 2026-11-12).
static const uint8_t fixture[] = {
  0x54,0x2c,0x78,0x0e,0xc2,0x47,0x62,0x02,0xe5,0x63,0x02,0xe3,0x68,0x02,0xe5,0x6e,
  0x02,0xe3,0x74,0x02,0xe2,0x7b,0x02,0xe6,0x84,0x02,0xe2,0x8d,0x02,0xe4,0x97,0x02,
  0xe3,0xe4,0x01,0xe3,0xd2,0x01,0xe8,0xc1,0x01,0xe8,0xc9,0x4e,0x52,0x11,0x0e};
// Actual S9 frame, 2026-12-22: 8 points, invalid flag 0x8000.
static const uint8_t s9fixture[] = {
    0x55,0xaa,0x03,0x08,0x35,0x4e,0xec,0xe9,
    0x00,0x80,0x00,0x00,0x80,0x00,0x00,0x80,0x00,0x00,0x80,0x00,
    0x00,0x80,0x00,0x66,0x01,0x04,0x00,0x80,0x00,0x00,0x80,0x00,
    0x7b,0xeb,0x35,0x3d};
int main(){
    static_assert(sizeof(s9fixture)==36);
    assert(s9Checksum(s9fixture)==0x3d35);
    Decoder s9(LidarModel::S9);Frame s9f{};
    for(auto b:s9fixture)s9.feed(b,s9f);
    assert(s9.good==1&&s9.bad==0&&s9f.count==8);
    assert(s9f.speed==0x4e35 && std::abs(s9f.rpm-312.828125f)<0.001f);
    assert(s9f.points[0].angle==29569 && s9f.points[0].mm==0);
    assert(s9f.points[5].mm==358&&s9f.points[5].intensity==4);
    assert(s9f.points[7].angle==30192);
    for(size_t i=0;i<sizeof(s9fixture);++i)s9.feed(s9fixture[i]^(i==12?1:0),s9f);
    assert(s9.good==1&&s9.bad==1);
    // Partial header and lost bytes must resynchronise without consuming a good frame.
    for(uint8_t b:{0x55,0xaa,0x03,0x55,0xaa,0x03,0x08,0xff})s9.feed(b,s9f);
    for(auto b:s9fixture)s9.feed(b,s9f);
    assert(s9.good==2);
    // Synthetic frame that crosses zero at known native S9 angles.
    uint8_t wrap[36];std::memcpy(wrap,s9fixture,sizeof(wrap));
    auto put=[](uint8_t* p,uint16_t v){p[0]=uint8_t(v);p[1]=uint8_t(v>>8);};
    put(wrap+6,0xa000+358*64);put(wrap+32,0xa000+5*64);
    put(wrap+34,s9Checksum(wrap));
    for(auto b:wrap)s9.feed(b,s9f);
    assert(s9f.points[0].angle==35800&&s9f.points[2].angle==0&&s9f.points[7].angle==500);
    Decoder etaWrong(LidarModel::Eta),s9Wrong(LidarModel::S9);
    for(auto b:s9fixture)etaWrong.feed(b,s9f);
    for(auto b:fixture)s9Wrong.feed(b,s9f);
    assert(!etaWrong.good&&!s9Wrong.good);
    std::cout<<"PASS: S9 checksum, 8-sample frame, no-return flag, angle wrap, resync, model selection\n";
    static_assert(sizeof(fixture)==47);
    assert(crc8(fixture,46)==fixture[46]);
    Decoder d; Frame f{};
    assert(!d.feed(0x54,f)); assert(!d.feed(0x00,f));
    for(auto b:fixture)d.feed(b,f);
    assert(d.good==1 && d.bad==0);
    assert(f.count==12 && std::abs(f.rpm-3704/6.0f)<0.001f && f.speed==3704 && f.points[0].angle==18370 && f.points[0].mm==610 && f.points[0].intensity==229);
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
    // Held at boot must not trigger START; bounce emits just one press.
    PanelButton button; button.begin(true,0);
    assert(!button.update(true,100));
    assert(!button.update(false,101));
    assert(!button.update(false,131));
    assert(!button.update(true,150));
    assert(!button.update(false,160));
    assert(!button.update(true,170));
    assert(!button.update(true,199));
    assert(button.update(true,200));
    assert(!button.update(true,1000));
    assert(!button.update(false,1001));
    assert(!button.update(false,1031));
    assert(!button.update(true,1040));
    assert(button.update(true,1070));
    ButtonArm arm;
    assert(!arm.open(1,0,false));
    assert(!arm.open(0,0,true));
    assert(arm.open(42,0,true));
    assert(!arm.open(43,1,true));
    assert(!arm.renew(43,1,true));
    assert(!arm.cancel(43));
    assert(arm.renew(42,2000,true));
    assert(arm.current(4499,true)==42);
    assert(arm.current(4500,true)==0);
    assert(arm.consume(4500,true)==0);
    assert(arm.open(43,4600,true));
    assert(arm.consume(4601,false)==0);
    assert(arm.open(44,0xfffffff0u,true));
    assert(arm.current(20,true)==44); // millis wrap
    assert(arm.consume(20,true)==44 && arm.current(20,true)==0);
    assert(arm.open(45,50,true));
    assert(arm.cancel(45) && !arm.current(51,true));
    assert(panelState(false,true,false,false,true,true,true)==PanelState::Armed);
    assert(panelState(false,false,true,false,true,true,true)==PanelState::Fault);
    assert(panelState(false,true,true,false,true,false,true)==PanelState::Scanning);
    assert(panelState(false,true,false,false,false,false,false)==PanelState::Locked);
    assert(panelColor(PanelState::Armed,0).g==32);
    assert(panelColor(PanelState::Done,500).g==0);
    std::cout<<"PASS: button debounce/boot hold, arm ownership/expiry/revoke/wrap, LED state priorities\n";
    std::cout<<"PASS: CRC fixture, resync, full revolution, bounded buffer, absolute step targets\n";
}
