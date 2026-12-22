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
