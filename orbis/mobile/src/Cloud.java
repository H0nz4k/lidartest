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
    private float fit,dx0,dz0,scanRange;
    private final float[] xs=new float[720],zs=new float[720];
    int offset=103;
    private int count,top,bottom;
    private Sweep source;
    private final Paint glow=new Paint(Paint.ANTI_ALIAS_FLAG);
    void bounds(int t,int b){top=t;bottom=b;invalidate();}
    private boolean demo;
    private final ScaleGestureDetector pinch;
    Cloud(Main activity){
        super(activity);setBackgroundColor(0xff030e16);
        pinch=new ScaleGestureDetector(activity,new ScaleGestureDetector.SimpleOnScaleGestureListener(){
            public boolean onScale(ScaleGestureDetector d){
                zoom=Math.max(.15f,Math.min(12f,zoom*d.getScaleFactor()));invalidate();return true;
            }
        });
        setContentDescription("3D body. Tažením otočit, dvěma prsty přiblížit.");
    }
    void reset(){yaw=data==slice?0:-.65f;pitch=data==slice?0:.38f;zoom=1;invalidate();}
    void show(Scan scan){
        if(data==scan.xyz && count==scan.points)return;
        if(data!=scan.xyz){data=scan.xyz;reset();}
        demo=false;count=scan.points;
        float range=.25f;
        for(int i=0;i<count*3;i++)range=Math.max(range,Math.abs(data[i]));
        scanRange=range;invalidate();
    }
    private final float[] slice=new float[720*3];
    void preview(Sweep sweep,long now){
        if(data!=slice){data=slice;demo=false;fit=0;reset();yaw=pitch=0;}
        count=0;
        synchronized(sweep){
            source=sweep;
            for(int i=0;i<720;i++){
                if(sweep.mm[i]==0 || now-sweep.seen[i]>350)continue;
                double t=Math.toRadians(i*.5+.25+offset),r=sweep.mm[i]*.001;
                add(r*Math.cos(t),0,r*Math.sin(t));
                xs[count-1]=data[count*3-3];zs[count-1]=data[count*3-1];
            }
        }
        if(count>25 && bottom>top){
            java.util.Arrays.sort(xs,0,count);java.util.Arrays.sort(zs,0,count);
            int i=count/60,j=count-i-1;
            float l=Math.min(0,xs[i]),r=Math.max(0,xs[j]),b=Math.min(0,zs[i]),t=Math.max(0,zs[j]);
            float goal=Math.min(.83f*getWidth()/Math.max(.35f,r-l),.78f*(bottom-top)/Math.max(.35f,t-b));
            float f=fit==0?1:.13f;
            fit+=(goal-fit)*f;dx0+=((l+r)/2-dx0)*f;dz0+=((b+t)/2-dz0)*f;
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
        // Window frame and a projecting eave in the offline sample.
        for(int i=0;i<600;i++){
            double t=rand.nextDouble();
            if(i%3==0)add(-2.8+3.6*t,1.15,.88);
            else if(i%3==1)add(-1.9+.9*t,1.02,i%2==0?.45:-.25);
            else add(i%2==0?-1.9:-1,1.02,.45-.7*t);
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
        float cy=(top+bottom)*.5f,cx=w/2;
        float area=Math.max(1,bottom-top);
        boolean live=data==slice;
        float k=Math.min(w/8.4f,area/7);
        if(live && fit>0)k=fit;
        if(!live && !demo && scanRange>0)k=.4f*Math.min(w,area)/scanRange;
        k*=zoom;
        float ca=(float)Math.cos(yaw),sa=(float)Math.sin(yaw),cb=(float)Math.cos(pitch),sb=(float)Math.sin(pitch);
        if(live){cx-=dx0*ca*k;cy+=(dz0*cb-dx0*sa*sb)*k;}
        c.save();c.clipRect(0,top,w,bottom);
        p.setShader(new RadialGradient(cx,cy,Math.max(w,area)*.8f,0xff123545,0xff030e16,Shader.TileMode.CLAMP));
        c.drawPaint(p);p.setShader(null);
        float step=1;
        while(step*k<46*d)step*=2;
        while(step*k>105*d)step/=2;
        if(step<1)step=(float)Math.ceil(step*100)/100;
        p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(.75f*d);
        p.setColor(0x443f899a);
        for(int i=1;i<=9;i++)c.drawCircle(cx,cy,i*step*k,p);
        for(int i=0;i<360;i+=15){
            double t=Math.toRadians(i);
            float vx=(float)Math.cos(t),vy=(float)Math.sin(t);
            p.setColor(i%90==0?0x66438095:0x263e8297);
            c.drawLine(cx,cy,cx+vx*area*2,cy+vy*area*2,p);
        }
        p.setStyle(Paint.Style.FILL);
        p.setStrokeWidth(d);p.setColor(0xff517887);
        for(int i=-60;i<=60;i++){
            float v=cy+i*step*k/5,len=(i%5==0?10:4)*d;
            c.drawLine(0,v,len,v,p);c.drawLine(w-len,v,w,v,p);
        }
        java.util.Arrays.fill(sizes,0);
        int stride=Math.max(1,(count+11999)/12000);
        for(int i=0;i<count;i+=stride){
            float a=data[i*3],b=data[i*3+1],z=data[i*3+2];
            int band=Math.min(5,Math.max(0,(int)((z+1.1)*1.6)));
            bands[band][sizes[band]++]=cx+(ca*a-sa*b)*k;
            bands[band][sizes[band]++]=cy+((sa*a+ca*b)*sb-z*cb)*k;
        }
        if(data==slice && source.fresh(android.os.SystemClock.elapsedRealtime())){
            double beam;float radius;
            synchronized(source){beam=Math.toRadians(source.angle*.01+offset);radius=source.mm[source.angle/50]*.001f*k;}
            postInvalidateDelayed(32);
            // Project the last measured S9 direction in the same plane as the samples.
            float r=(float)Math.cos(beam),z=(float)Math.sin(beam);
            float dx=ca*r,dy=sa*r*sb-z*cb;
            if(radius<=0)radius=step*k;
            if(yaw==0 && pitch==0){
                p.setShader(new SweepGradient(cx,cy,new int[]{0x60ffab47,0x00ffab47,0x00ffab47},new float[]{0,.12f,1}));
                c.save();c.rotate(-(float)Math.toDegrees(beam),cx,cy);
                c.drawCircle(cx,cy,radius,p);c.restore();p.setShader(null);
            }
            p.setColor(0xffffb858);
            c.drawCircle(cx,cy,5*d,p);
            c.drawLine(cx,cy,cx+radius*dx,cy+radius*dy,p);
            c.drawCircle(cx,cy,2*d,p);
        }
        glow.setStrokeCap(Paint.Cap.ROUND);p.setStrokeCap(Paint.Cap.ROUND);glow.setStrokeWidth(live?6*d:4*d);
        p.setStrokeWidth((data==slice?2.8f:1.15f)*d);
        for(int i=0;i<6;i++){
            glow.setColor(colors[i]);glow.setAlpha(18);
            c.drawPoints(bands[i],0,sizes[i],glow);
            p.setColor(colors[i]);c.drawPoints(bands[i],0,sizes[i],p);
        }
        c.restore();
        p.setTextSize(13*d);p.setTypeface(Typeface.MONOSPACE);
        p.setColor(demo?Main.GOLD:Main.MINT);
        String tag=demo?"DEMO":(data==slice?"2D":"3D")+" / "+count+" bodů";
        float y0=bottom-10*d;
        p.setShadowLayer(3*d,0,0,Main.BG);
        c.drawText(tag,w-16*d-p.measureText(tag),y0,p);
        float m=step,x0=16*d;
        p.setStrokeWidth(1.5f*d);p.setColor(Main.MUTED);
        c.drawLine(x0,y0,x0+k*m,y0,p);
        for(int i=0;i<=2;i++)c.drawLine(x0+k*m*i/2,y0-4*d,x0+k*m*i/2,y0+2*d,p);
        c.drawText(m<1?Math.round(m*100)+" cm":((int)m)+" m",x0,y0-9*d,p);
        p.clearShadowLayer();
    }
}
