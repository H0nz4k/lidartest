package cz.hanzhub.orbis.mobile;

public class TiltTest {
    public static void main(String[] args){
        for(int ms:new int[]{10,20,40}){
            Tilt t=new Tilt();
            t.sample(0,0,0,9.81f);
            assert t.aligned();
            for(int i=ms;i<=200;i+=ms)t.sample(i*1000000L,1,0,9.81f);
            assert Math.abs(t.side()-3.687)<.01 && !t.aligned();
            for(int i=200+ms;i<=2000;i+=ms)t.sample(i*1000000L,1,0,9.81f);
            assert Math.abs(t.side()-5.82)<.01;
            t.reset();
            assert !t.ready();
            t.sample(2100000000L,0,-1,1);
            assert t.side()==0 && t.slope()==-45;
            t.reset();
            t.sample(2200000000L,.14f,.14f,9.81f);
            assert !t.aligned();
            t.sample(4000000000L,0,0,-9.81f);
            assert !t.ready();
        }
    }
}
