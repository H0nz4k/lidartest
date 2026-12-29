package cz.hanzhub.orbis.mobile;

import android.graphics.*;
import android.view.*;
import java.util.Random;

/** Orthographic preview in metres. Only the preview is decimated. */
final class Cloud extends View {
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final float[][] bands=new float[6][24000];
    private final int[] sizes=new int[6];
    private final int[] colors={0xff439ef5,0xff27c8dc,0xff59ebcf,0xffa0fbdf,0xffffd18b,0xffffa669};
    private float yaw=-.65f,pitch=.38f,zoom=1,x,y;
    private float[] data;
    private int count;
    private boolean demo;
    private final ScaleGestureDetector pinch;
    Cloud(Main activity){
        super(activity);setBackgroundColor(0xff06141e);
        pinch=new ScaleGestureDetector(activity,new ScaleGestureDetector.SimpleOnScaleGestureListener(){
            public boolean onScale(ScaleGestureDetector d){
                zoom=Math.max(.15f,Math.min(12f,zoom*d.getScaleFactor()));invalidate();return true;
            }
        });
        setContentDescription("3D body. Tažením otočit, dvěma prsty přiblížit.");
    }
    void reset(){yaw=-.65f;pitch=.38f;zoom=1;invalidate();}
    void show(Scan scan){
        if(data==scan.xyz && count==scan.points)return;
        if(data!=scan.xyz)reset();
        demo=false;data=scan.xyz;count=scan.points;invalidate();
    }
    private final float[] slice=new float[720*3];
    void preview(Sweep sweep,long now){
        if(data!=slice){data=slice;demo=false;reset();yaw=pitch=0;}
        count=0;
        synchronized(sweep){
            for(int i=0;i<720;i++){
                if(sweep.mm[i]==0 || now-sweep.seen[i]>350)continue;
                double t=Math.toRadians(i*.5+.25+103),r=sweep.mm[i]*.001;
                add(r*Math.cos(t),0,r*Math.sin(t));
            }
        }
        invalidate();
    }
    void demo(){
        if(demo)return;
        Random rand=new Random(31);
        data=new float[10000*3];count=0;demo=true;
        for(int i=0;i<4700;i++)add(rand.nextFloat()*8-4,rand.nextFloat()*5-2.5,-1+rand.nextFloat()*.06);
        for(int i=0;i<2700;i++){
            double a=rand.nextDouble()*2-1,b=rand.nextDouble()*2-1;
            if(i%3==0)add(-1+1.6*a,b,1+.85*(1-Math.abs(a)));
            else if(i%3==1)add(-1+1.6*a,1,b);
            else add(.6,a,b);
        }
        for(int i=0;i<1900;i++){
            double a=rand.nextDouble()*6.28,z=rand.nextDouble()*2-1,r=Math.sqrt(1-z*z)*rand.nextDouble();
            if(i<220)add(2.2+.08*Math.cos(a),.08*Math.sin(a),z);
            else add(2.2+r*Math.cos(a),r*Math.sin(a),1.2+z*1.35);
        }
        reset();
    }
    private void add(double a,double b,double c){
        data[count*3]=(float)a;data[count*3+1]=(float)b;data[count*3+2]=(float)c;count++;
    }
    public boolean onTouchEvent(MotionEvent e){
        pinch.onTouchEvent(e);
        int action=e.getActionMasked();
        if(action==MotionEvent.ACTION_DOWN)getParent().requestDisallowInterceptTouchEvent(true);
        if(action==MotionEvent.ACTION_MOVE && e.getPointerCount()==1){
            yaw+=(e.getX()-x)*4/getWidth();
            pitch=Math.max(-1.57f,Math.min(1.57f,pitch+(e.getY()-y)*3/getHeight()));
            invalidate();
        }
        x=e.getX();y=e.getY();return true;
    }
    protected void onDraw(Canvas c){
        float d=getResources().getDisplayMetrics().density,w=getWidth(),h=getHeight();
        p.setStrokeWidth(d);p.setColor(0xff102934);
        for(float u=w/2% (32*d);u<w;u+=32*d)c.drawLine(u,0,u,h,p);
        for(float v=h/2% (32*d);v<h;v+=32*d)c.drawLine(0,v,w,v,p);
        float k=Math.min(w/10,h/7)*zoom;
        float ca=(float)Math.cos(yaw),sa=(float)Math.sin(yaw),cb=(float)Math.cos(pitch),sb=(float)Math.sin(pitch);
        java.util.Arrays.fill(sizes,0);
        int stride=Math.max(1,(count+11999)/12000);
        for(int i=0;i<count;i+=stride){
            float a=data[i*3],b=data[i*3+1],z=data[i*3+2];
            int band=Math.min(5,Math.max(0,(int)((z+1.1)*1.6)));
            bands[band][sizes[band]++]=w*.5f+(ca*a-sa*b)*k;
            bands[band][sizes[band]++]=h*.54f+((sa*a+ca*b)*sb-z*cb)*k;
        }
        p.setStrokeWidth(1.45f*d);
        for(int i=0;i<6;i++){p.setColor(colors[i]);c.drawPoints(bands[i],0,sizes[i],p);}
        p.setTextSize(13*d);p.setTypeface(Typeface.MONOSPACE);p.setColor(Main.TEXT);
        c.drawText(demo?"DEMO  /  UKÁZKOVÁ DATA":(data==slice?"ŽIVĚ  /  2D  /  ":"3D  /  ")+count+" bodů",12*d,21*d,p);
        float m=k>w*.34f?.1f:k<w*.035f?5:1;
        p.setStrokeWidth(2*d);p.setColor(Main.MINT);c.drawLine(12*d,h-13*d,12*d+k*m,h-13*d,p);
        c.drawText(m==.1f?"10 cm":((int)m)+" m",12*d,h-20*d,p);
    }
}
