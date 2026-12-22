#include "scan_core.h"
#include <fstream>
#include <iostream>
#include <cassert>
#include <cstdlib>
using namespace hanzscan;

// Replay raw, private files locally; no raw capture committed.
// Expected totals are from the independently tested Python decoder.
void replay(const char* path,LidarModel model) {
    std::ifstream in(path,std::ios::binary);
    if (!in) {std::cerr<<"Cannot open "<<path<<"\n";std::exit(2);}
    Decoder decoder(model);Frame frame{};Revolution rev;
    unsigned points=0,valid=0,turns=0,turnPoints=0,maxTurn=0;
    for(char byte;in.get(byte);) {
        if(!decoder.feed(uint8_t(byte),frame))continue;
        assert(frame.count==(model==LidarModel::S9?8:12));
        for(unsigned i=0;i<frame.count;++i) {
            const auto& p=frame.points[i];assert(p.angle<36000);
            ++points;valid+=p.mm!=0;
            rev.feed(p);
            assert(!rev.overflow);
            if(rev.done) {
                ++turns;turnPoints+=rev.count;
                if(rev.count>maxTurn)maxTurn=rev.count;
                rev.reset();rev.feed(p);
            }
        }
    }
    std::cout<<modelName(model)<<": "<<decoder.good<<" frames, "<<decoder.bad<<" rejected, "<<points
        <<" samples, "<<valid<<" returns, "<<turns<<" captured revolutions (rearmed after each), "
        <<maxTurn<<" max returns in captured revolution\n";
    assert(decoder.bad==0);
    assert(decoder.good==(model==LidarModel::S9?2602u:1884u));
    assert(points==(model==LidarModel::S9?20816u:22608u));
    assert(valid==(model==LidarModel::S9?15165u:16170u));
    assert(turns>0&&turnPoints>0&&maxTurn<=Revolution::CAPACITY);
}
int main(int argc,char** argv){
    if(argc!=3){std::cerr<<"Usage: replay_captures eta.bin s9.bin\n";return 2;}
    replay(argv[1],LidarModel::Eta);replay(argv[2],LidarModel::S9);
}
