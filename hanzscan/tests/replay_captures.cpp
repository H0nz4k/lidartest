#include "scan_core.h"
#include <fstream>
#include <iostream>
#include <cassert>
#include <cstdlib>
using namespace hanzscan;

// Replay raw, private files locally; no raw capture committed.
// Expected totals are from the independently tested Python decoder.
void replay(const char* path,LidarModel model,unsigned expectedFrames,unsigned expectedPoints,unsigned expectedValid,unsigned expectedMax) {
    std::ifstream in(path,std::ios::binary);
    if (!in) {std::cerr<<"Cannot open "<<path<<"\n";std::exit(2);}
    Decoder decoder(model);Frame frame{};Revolution rev;
    unsigned points=0,valid=0,turns=0,turnPoints=0,maxTurn=0,maxDistance=0;
    for(char byte;in.get(byte);) {
        if(!decoder.feed(uint8_t(byte),frame))continue;
        assert(frame.count==(model==LidarModel::S9?8:12));
        for(unsigned i=0;i<frame.count;++i) {
            const auto& p=frame.points[i];assert(p.angle<36000);
            ++points;valid+=p.mm!=0;if(p.mm>maxDistance)maxDistance=p.mm;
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
        <<maxTurn<<" max returns in captured revolution, "<<maxDistance<<" mm maximum observed\n";
    assert(decoder.bad==0);
    assert(decoder.good==expectedFrames);
    assert(points==expectedPoints);
    assert(valid==expectedValid);
    assert(maxDistance==expectedMax);
    assert(turns>0&&turnPoints>0&&maxTurn<=Revolution::CAPACITY);
}
int main(int argc,char** argv){
    if(argc!=3 && argc!=5){std::cerr<<"Usage: replay_captures eta.bin s9.bin [s9-outdoor.bin s9-large.bin]\n";return 2;}
    replay(argv[1],LidarModel::Eta,1884,22608,16170,2408);
    replay(argv[2],LidarModel::S9,2602,20816,15165,2672);
    if(argc==5) {
        replay(argv[3],LidarModel::S9,15636,125088,86635,8665);
        replay(argv[4],LidarModel::S9,15644,125152,40042,8922);
    }
}
