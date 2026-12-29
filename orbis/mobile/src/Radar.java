package cz.hanzhub.orbis.mobile;

import android.content.Context;
import android.graphics.*;
import android.view.View;

final class Radar extends View {
    private final Sweep sweep;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final float scale;
    private long time;
    private final int[] ranges=new int[720];
    private final long[] timestamps=new long[720];
    Radar(Context c,Sweep sweep){
        super(c);this.sweep=sweep;
        scale=getResources().getDisplayMetrics().density;
        p.setTypeface(Typeface.MONOSPACE);
        p.setTextSize(12*scale);
        setContentDescription("Řez rovinou LiDARu, dosah grafu šest metrů");
    }
    void update(long now){time=now;invalidate();}
    protected void onDraw(Canvas c){
        float r=.445f*Math.min(getWidth(),getHeight());
        c.translate(getWidth()/2f,getHeight()/2f);
        p.setStyle(Paint.Style.FILL);p.setColor(0xff061521);c.drawCircle(0,0,r,p);
        p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(scale);p.setColor(0xff284956);
        for(int i=1;i<=3;i++)c.drawCircle(0,0,r*i/3,p);
        for(int i=0;i<36;i++){
            c.drawLine(0,-r,0,i%9==0?0:-r+scale*(i%3==0?8:3),p);c.rotate(10);
        }
        p.setStyle(Paint.Style.FILL);p.setColor(0xffaac5ce);
        for(int i=1;i<=3;i++)c.drawText((i*2)+" m",5*scale,-r*i/3+14*scale,p);
        int angle;
        long lastFrame;
        synchronized(sweep){
            angle=sweep.angle;lastFrame=sweep.lastFrame;
            System.arraycopy(sweep.mm,0,ranges,0,ranges.length);
            System.arraycopy(sweep.seen,0,timestamps,0,timestamps.length);
        }
        if(lastFrame>0&&time-lastFrame<1000){
            c.save();c.rotate(angle/100f);p.setColor(0x8870eacc);
            c.drawLine(0,0,0,-r,p);c.restore();
        }
        for(int i=0;i<ranges.length;i++){
            int distance=ranges[i];
            long age=time-timestamps[i];
            if(distance==0||distance>6000||age>=950)continue;
            double a=Math.toRadians(i*.5);
            float d=distance*r/6000;
            p.setColor(distance<500?0xffffc472:0xff65f5ce);
            p.setAlpha((int)(255*(1-Math.max(0,age)/950f)));
            c.drawCircle((float)Math.sin(a)*d,-(float)Math.cos(a)*d,1.7f*scale,p);
        }
        p.setColor(0xff62f5c6);c.drawCircle(0,0,3*scale,p);
    }
}
