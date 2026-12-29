package cz.hanzhub.orbis.mobile;

final class Tilt {
    static final double RANGE=20;
    private long last=-1;
    private double x,y,z;

    void reset(){last=-1;}

    void sample(long time,float a,float b,float c){
        // Use sensor time so smoothing is independent of the screen refresh rate.
        double k=last<0 || time<=last || time-last>1000000000L
                ? 1 : -Math.expm1(-(time-last)/200000000.0);
        last=time;
        x+=k*(a-x);
        y+=k*(b-y);
        z+=k*(c-z);
    }

    boolean ready(){return last>=0 && z>0;}
    double side(){return Math.toDegrees(Math.atan2(x,z));}
    double slope(){return Math.toDegrees(Math.atan2(y,z));}
    boolean aligned(){return ready() && Math.toDegrees(Math.atan2(Math.hypot(x,y),z))<=1;}
}
