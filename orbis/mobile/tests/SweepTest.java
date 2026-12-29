package cz.hanzhub.orbis.mobile;
import java.nio.charset.StandardCharsets;

public class SweepTest {
    static void send(Sweep sweep,String text){
        for(byte b:text.getBytes(StandardCharsets.US_ASCII))sweep.feed(new byte[]{b},1,5000);
    }
    public static void main(String[] args){
        Sweep sweep=new Sweep();
        send(sweep,"FW,0.2.1,STEP,0,EN_LOW,0\n");
        assert !sweep.motorReady(5001);
        send(sweep,"FW,0.3.0,STEP,20,EN_LOW,0\n");
        assert sweep.motorReady(5001) && sweep.motorStatus(5100).contains("20 / 20");
        assert !sweep.motorReady(6800) && !sweep.turns(5001);
        for(int mode=1;mode<=5;mode++){
            int steps=mode==1?20:mode<4?800:1600;
            send(sweep,"FW,0.4.0,STEP,0,EN_LOW,1,JOG,"+mode+"\n");
            assert sweep.matchesTurn(mode,5010) && !sweep.matchesTurn(mode+1,5010);
            assert !sweep.idle(5010) && !sweep.turns(6800);
            send(sweep,"FW,0.4.0,STEP,"+steps+",EN_LOW,0,JOG,"+mode+"\n");
            assert sweep.idle(5010) && sweep.motorStatus(5010).contains(steps+" / "+steps);
            assert sweep.light(5010)==0xa0;
            send(sweep,"FW,0.4.0,STEP,"+(steps+1)+",EN_LOW,0,JOG,"+mode+"\n");
            assert !sweep.motorReady(5010);
        }
        send(sweep,"FW,0.4.0,STEP,0,EN_LOW,0,JOG,6\n");
        assert !sweep.motorReady(5010);
        sweep.clear();
        assert !sweep.motorReady(5001);
        send(sweep,"other firmware\nORBIS,0.1.0,1,360,10,2,1\n");
        assert sweep.ready&&sweep.good==10&&sweep.bad==2&&sweep.dropped==1;
        String valid="S9,10,4294967295,19200,35999:555,0:122,50:0,100:1,150:20,200:30,250:40,300:50\n";
        send(sweep,valid);
        send(sweep,"FW,0.4.0,STEP,0,EN_LOW,0,JOG,1\n");
        assert !sweep.canTestRgb(5001);
        send(sweep,"RGB,0\n");
        assert sweep.canTestRgb(5001);
        for(int i=1;i<=3;i++){
            send(sweep,"RGB,"+i+"\n");
            assert sweep.rgb(5001)==i && !sweep.canTestRgb(5001) && sweep.rgb(7000)==-1;
        }
        send(sweep,"RGB,0\nFW,0.4.0,STEP,1,EN_LOW,1,JOG,1\n");
        assert !sweep.canTestRgb(5001);
        assert sweep.mm[719]==555&&sweep.mm[0]==122&&sweep.mm[1]==0&&sweep.mm[6]==50;
        assert sweep.status(5200).contains("300 ot/min");
        send(sweep,valid.replace("555","100").replace("300:50","36000:1"));
        assert sweep.errors==1&&sweep.mm[719]==555;
        assert sweep.status(8000).contains("Bez aktuálních");
        sweep.clear();
        assert sweep.mm[719]==0&&sweep.lastReport==0;
        send(sweep,"FW,0.3.1,STEP,0,EN_LOW,0\nORBIS,0.1.0,1,123,48336,0,7893\n");
        assert sweep.motorReady(5100);
        for(int i=0;i<50000;i++){
            if(i==202 || i==203)continue;
            String s=valid.replace("S9,10,","S9,"+(48000+i)+",");
            byte[] data=s.getBytes(StandardCharsets.US_ASCII);
            sweep.feed(data,data.length,5100+i);
            if(i==100)sweep.feed(data,data.length,5100+i);
        }
        assert sweep.frames==49998 && sweep.missing==2 && sweep.duplicates==1;
        assert sweep.dropped==7893 && sweep.errors==0;
        send(sweep,valid);
        assert sweep.restarts==1 && sweep.missing==2;
        sweep.clear();
        send(sweep,valid.replace("S9,10,","S9,4294967295,"));
        send(sweep,valid.replace("S9,10,","S9,0,"));
        assert sweep.frames==2 && sweep.missing==0 && sweep.restarts==0;
        System.out.println("PASS: packet splits, RPM, wrap, invalid row rejection, timeout, reset");
    }
}
