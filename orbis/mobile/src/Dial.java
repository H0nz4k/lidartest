package cz.hanzhub.orbis.mobile;

import android.graphics.*;
import android.view.View;
import java.util.Locale;

final class Dial extends View {
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Sweep sweep;
    Dial(Main main,Sweep s){super(main);sweep=s;setContentDescription("Úhel posledního pohybu podle impulzů");}
    protected void onDraw(Canvas c){
        float d=getResources().getDisplayMetrics().density;
        float r=Math.min(getWidth()*.39f,getHeight()*.64f);
        c.translate(getWidth()/2f,getHeight()*.74f);
        float angle=sweep.stepAngle();
        p.setTextAlign(Paint.Align.CENTER);p.setTextSize(13*d);p.setTypeface(Typeface.MONOSPACE);
        for(int i=-180;i<=180;i+=5){
            float a=i*.6f;
            c.save();c.rotate(a);
            p.setColor(i%45==0?Main.TEXT:0xff507186);p.setStrokeWidth((i%45==0?2:1)*d);
            c.drawLine(0,-r,0,-r+(i%45==0?14:6)*d,p);
            if(i%45==0){
                c.translate(0,-r-12*d);c.rotate(-a);c.drawText(Math.abs(i)+"°",0,4*d,p);
            }
            c.restore();
        }
        p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(4*d);p.setColor(0xff244456);
        float q=r-21*d;
        c.drawArc(-q,-q,q,q,-198,216,false,p);
        p.setColor(0xffffb556);c.drawArc(-q,-q,q,q,-90,angle*.6f,false,p);
        p.setStyle(Paint.Style.FILL);c.save();c.rotate(angle*.6f);c.drawCircle(0,-q,6*d,p);c.restore();
        p.setColor(Main.MUTED);c.drawText("ODHAD Z KROKŮ",0,-39*d,p);
        p.setColor(Main.TEXT);p.setTextSize(24*d);p.setTypeface(Typeface.DEFAULT_BOLD);
        c.drawText(String.format(Locale.getDefault(),"%.1f°",Math.abs(angle)),0,-7*d,p);
    }
}
