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
        assert !sweep.motorReady(6800);
        sweep.clear();
        assert !sweep.motorReady(5001);
        send(sweep,"other firmware\nORBIS,0.1.0,1,360,10,2,1\n");
        assert sweep.ready&&sweep.good==10&&sweep.bad==2&&sweep.dropped==1;
        String valid="S9,10,4294967295,19200,35999:555,0:122,50:0,100:1,150:20,200:30,250:40,300:50\n";
        send(sweep,valid);
        assert sweep.mm[719]==555&&sweep.mm[0]==122&&sweep.mm[1]==0&&sweep.mm[6]==50;
        assert sweep.status(5200).contains("300 ot/min");
        send(sweep,valid.replace("555","100").replace("300:50","36000:1"));
        assert sweep.errors==1&&sweep.mm[719]==555;
        assert sweep.status(8000).contains("Bez aktuálních");
        sweep.clear();
        assert sweep.mm[719]==0&&sweep.lastReport==0;
        System.out.println("PASS: packet splits, RPM, wrap, invalid row rejection, timeout, reset");
    }
}
