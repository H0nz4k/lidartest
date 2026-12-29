package cz.hanzhub.orbis.mobile;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.hardware.*;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.hardware.usb.*;
import android.location.*;
import android.media.*;
import android.os.*;
import android.util.Size;
import android.view.*;
import android.widget.*;
import java.util.*;

public class Main extends Activity implements SensorEventListener, LocationListener {
    static final int BG=0xff08131f, PANEL=0xff152636, TEXT=0xffedf6fb, MINT=0xff70dec1, MUTED=0xffa6bace, GOLD=0xfff2ca84;
    static final String USB="cz.hanzhub.orbis.mobile.USB";
    final Handler ui=new Handler(Looper.getMainLooper());
    SensorManager sensors;
    LocationManager gps;
    CameraManager cameras;
    UsbManager usb;
    TextView link,level,rates,location,cameraInfo;
    Button connect,locate,shoot;
    ImageView photo;
    Horizon horizon;
    final Tilt tilt=new Tilt();
    LinearLayout list, lenses;
    Field field;
    ScrollView scroll;
    boolean active, locating, reading, sampling;
    volatile int usbEpoch;
    final UsbLog log=new UsbLog();
    final Sweep sweep=new Sweep();
    Radar radar;
    TextView telemetry;
    SeekBar exposure;
    Button live,format;
    Button motor,rgb;
    final Button[] tabs=new Button[4];
    LinearLayout[] panes;
    int tab;
    TextView battery,usbState;
    Dial motion;
    boolean manualDisconnect;
    void selectTab(int index){
        if(pressedAt!=0)return;
        if(index!=tab)clearPath.setChecked(false);
        tab=index;
        live.setVisibility(!reading || index==1?View.VISIBLE:View.GONE);
        for(int i=0;i<tabs.length;i++){
            boolean chosen=i==index;
            tabs[i].setSelected(chosen);
            tabs[i].setTextColor(chosen?MINT:MUTED);
            tabs[i].setBackground(panel(chosen?0xff183c40:BG));
        }
        for(int i=0;i<panes.length;i++)panes[i].setVisibility((i==4?2:i==5?0:i)==index?View.VISIBLE:View.GONE);
        if(index!=2)stopGps();
        if(index!=3)closeCamera();
        scroll.scrollTo(0,0);
        if(reading && continuous)refreshLog();
    }
    void batteryReading(){
        Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int n=i==null?-1:i.getIntExtra(BatteryManager.EXTRA_LEVEL,-1);
        int max=i==null?0:i.getIntExtra(BatteryManager.EXTRA_SCALE,0);
        int status=i==null?0:i.getIntExtra(BatteryManager.EXTRA_STATUS,0);
        String time=new java.text.SimpleDateFormat("HH:mm",Locale.getDefault()).format(new Date());
        String value=n<0 || max<=0 || n>max?"Baterie nedostupná":Math.round(n*100f/max)+" %"+
            (status==BatteryManager.BATTERY_STATUS_CHARGING?" · nabíjení":"")+" · "+time;
        battery.setText(value);
        field.power.setText(value);
    }
    final Runnable powerTick=new Runnable(){
        public void run(){batteryReading();ui.postDelayed(this,30000);}
    };
    volatile long rgbRequest;
    long rgbWait;
    final String[] colors={"Test RGB","Červená · D4","Zelená · D5","Modrá · D6"};
    final int[] inks={TEXT,0xffff8080,MINT,0xff80baff};
    TextView motorInfo;
    volatile long holdUntil;
    volatile int command=1;
    final Button[] turns=new Button[4];
    CheckBox clearPath;
    long releasedAt;
    boolean acknowledged;
    volatile boolean canWrite;
    long pressedAt;
    TextView output,stats;
    ScrollView terminal;
    LinearLayout console;
    boolean hex,continuous;
    int camEpoch;
    CameraDevice device;
    ImageReader reader,preview;
    boolean upright=true;
    final Meter accel=new Meter(),gyro=new Meter();
    static class Meter {
        long start;
        int n;
        String hz="…";
        void tick(long time){
            if(start==0){start=time;return;}
            n++;
            if(time-start>=800000000L){
                hz=Math.round(n*1e9/(time-start))+" Hz";
                start=time;n=0;
            }
        }
        void reset(){start=0;n=0;hz="…";}
    }
    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    GradientDrawable panel(int color){
        GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(5));return g;
    }
    LinearLayout group(LinearLayout parent){
        LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);
        l.setBackground(panel(PANEL));l.setPadding(dp(16),dp(14),dp(16),dp(14));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(12);parent.addView(l,lp);return l;
    }
    TextView label(LinearLayout p,String text,int size,int color){
        TextView t=new TextView(this);t.setText(text);t.setTextColor(color);t.setTextSize(size<=13?13:size>16?24:16);
        t.setPadding(0,dp(3),0,dp(4));t.setLineSpacing(dp(2),1);
        if(size>15)t.setTypeface(Typeface.create("sans-serif-medium",0));
        p.addView(t,new LinearLayout.LayoutParams(-1,-2));return t;
    }
    Button action(LinearLayout p,String name,View.OnClickListener onClick){
        Button b=new Button(this);b.setAllCaps(false);b.setText(name);b.setTextSize(16);b.setTextColor(BG);
        b.setBackground(panel(MINT));b.setOnClickListener(onClick);b.setMinHeight(dp(48));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(9);p.addView(b,lp);return b;
    }
    boolean allowed(String permission){return checkSelfPermission(permission)==PackageManager.PERMISSION_GRANTED;}
    public void onCreate(Bundle saved){
        super.onCreate(saved);
        sensors=getSystemService(SensorManager.class);gps=getSystemService(LocationManager.class);
        usb=getSystemService(UsbManager.class);cameras=getSystemService(CameraManager.class);
        scroll=new ScrollView(this);scroll.setBackgroundColor(BG);
        scroll.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});
        list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        list.setPadding(dp(16),dp(4),dp(16),dp(20));scroll.addView(list);
        LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);list.addView(header);
        Button back=action(header,"‹  Orbis Scan",v->diagnostics(false));
        back.setLayoutParams(new LinearLayout.LayoutParams(-2,dp(48)));
        back.setPadding(0,0,dp(8),0);back.setBackground(panel(BG));back.setTextColor(MINT);
        battery=label(header,"",13,MUTED);battery.setGravity(Gravity.END);
        LinearLayout strip=new LinearLayout(this);list.addView(strip);
        String[] pages={"Motor","USB","Čidla","Foto"};
        for(int i=0;i<4;i++){
            int index=i;
            Button b=tabs[i]=action(strip,pages[i],v->selectTab(index));
            b.setLayoutParams(new LinearLayout.LayoutParams(0,dp(48),1));b.setPadding(0,0,0,0);
        }
        usbState=label(list,"",13,MUTED);
        live=action(list,"Připojit USB",v->{if(reading){manualDisconnect=true;stopUsb();}else testUsb(true);});
        LinearLayout u=group(list);
        u.setPadding(0,0,0,0);u.setBackgroundColor(BG);
        motion=new Dial(this,sweep);
        u.addView(motion,new LinearLayout.LayoutParams(-1,dp(210)));
        motorInfo=label(u,"",13,MUTED);motorInfo.setGravity(Gravity.CENTER);
        motor=action(u,"Krátký test · 20 impulzů",null);
        motor.setBackground(panel(0xff204353));motor.setTextColor(TEXT);
        motorInfo.setVisibility(View.GONE);
        bindHold(motor,1);
        clearPath=new CheckBox(this);
        clearPath.setText("Volná dráha · 3 200 imp./ot.");
        clearPath.setTextSize(16);clearPath.setTextColor(TEXT);clearPath.setMinHeight(dp(48));
        u.addView(clearPath);
        String[] names={"← 90°","90° →","← 180°","180° →"};
        for(int i=0;i<4;i+=2){
            LinearLayout row=new LinearLayout(this);u.addView(row);
            for(int k=i;k<i+2;k++){
                Button b=turns[k]=action(row,names[k],null);
                LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(50),1);
                lp.setMargins(dp(2),dp(2),dp(2),dp(2));b.setLayoutParams(lp);
                b.setContentDescription((k%2==0?"Doleva ":"Doprava ")+(k<2?"90°":"180°"));
                b.setBackground(panel(0xff244156));b.setTextColor(TEXT);
                bindHold(b,k+2);
            }
        }
        clearPath.setOnCheckedChangeListener((v,checked)->turnControls());
        turnControls();
        label(u,"Drž 1,5 s pro start. Puštěním zastavíš.",13,MUTED);
        LinearLayout led=group(list);
        led.setBackgroundColor(BG);led.setPadding(0,0,0,0);led.setOrientation(LinearLayout.HORIZONTAL);
        for(int color:new int[]{0xffff6554,0xff68efaf,0xff569aff}){
            View dot=new View(this);dot.setBackground(panel(color));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(dp(12),dp(12));lp.rightMargin=dp(5);lp.gravity=Gravity.CENTER_VERTICAL;led.addView(dot,lp);
        }
        rgb=action(led,"Test RGB",v->{
            long now=SystemClock.elapsedRealtime();
            if(pressedAt!=0 || !motorReady() || !sweep.canTestRgb(now))return;
            rgbWait=now+1500;
            rgbRequest=now+350;
            rgb.setEnabled(false);rgb.setText("Čekám na XIAO");
        });
        rgb.setBackground(panel(PANEL));rgb.setTextColor(TEXT);rgb.setEnabled(false);
        LinearLayout usbPane=group(list);
        label(usbPane,"USB · XIAO C3",19,TEXT);
        link=label(usbPane,"",13,MUTED);
        label(usbPane,"Orbis Scan 0.8.0 · Android "+Build.VERSION.RELEASE+" · "+
            String.format(Locale.getDefault(),"%.1f GB",getFilesDir().getUsableSpace()/1e9),13,MUTED);
        connect=action(usbPane,"Ověřit USB",v->testUsb(false));
        connect.setBackground(panel(BG));connect.setTextColor(TEXT);
        console=new LinearLayout(this);console.setOrientation(LinearLayout.VERTICAL);
        usbPane.addView(console);console.setVisibility(View.GONE);
        radar=new Radar(this,sweep);
        console.addView(radar,new LinearLayout.LayoutParams(-1,dp(232)));
        telemetry=label(console,"",15,TEXT);
        stats=label(console,"",15,MINT);
        terminal=new ScrollView(this);terminal.setBackground(panel(BG));
        terminal.setPadding(dp(9),dp(6),dp(9),dp(6));
        console.addView(terminal,new LinearLayout.LayoutParams(-1,dp(195)));
        output=new TextView(this);output.setTextSize(15);output.setTypeface(Typeface.MONOSPACE);
        output.setTextColor(TEXT);terminal.addView(output);
        LinearLayout tools=new LinearLayout(this);console.addView(tools);
        format=action(tools,"Zobrazit HEX",v->{hex=!hex;refreshLog();});
        Button clear=action(tools,"Vyčistit",v->{log.clear(SystemClock.elapsedRealtime());sweep.clear();refreshLog();});
        for(Button button:new Button[]{format,clear}){
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1);
            lp.setMargins(dp(2),dp(6),dp(2),0);button.setLayoutParams(lp);
            button.setBackground(panel(BG));button.setTextColor(MINT);
        }
        LinearLayout m=group(list);label(m,"Vodováha",19,TEXT);
        LinearLayout modes=new LinearLayout(this);
        m.addView(modes);
        Button vertical=action(modes,"Na výšku",v->setMode(true));
        Button flat=action(modes,"Na stole",v->setMode(false));
        modeButtons=new Button[]{vertical,flat};
        for(Button button:modeButtons){
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1);
            lp.setMargins(dp(2),dp(5),dp(2),0);button.setLayoutParams(lp);
        }
        horizon=new Horizon();m.addView(horizon,new LinearLayout.LayoutParams(-1,dp(155)));
        level=label(m,"",15,MINT);level.setGravity(Gravity.CENTER);
        level.setTypeface(Typeface.MONOSPACE);
        setMode(getPreferences(0).getBoolean("upright",true));
        rates=label(m,"",15,MUTED);
        LinearLayout c=group(list);label(c,"Fotoaparáty",19,TEXT);
        TextView ev=label(c,"Korekce expozice   0 EV",15,MINT);
        exposure=new SeekBar(this);exposure.setMax(12);exposure.setProgress(6);
        exposure.setProgressTintList(android.content.res.ColorStateList.valueOf(MINT));
        exposure.setThumbTintList(android.content.res.ColorStateList.valueOf(MINT));
        c.addView(exposure,new LinearLayout.LayoutParams(-1,dp(48)));
        exposure.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar s,int n,boolean user){
                ev.setText(String.format(Locale.getDefault(),"Korekce expozice   %+.2f EV",(n-6)/3f));
            }
            public void onStartTrackingTouch(SeekBar s){}
            public void onStopTrackingTouch(SeekBar s){}
        });
        lenses=new LinearLayout(this);lenses.setOrientation(LinearLayout.VERTICAL);c.addView(lenses);
        cameraInfo=label(c,"",15,MUTED);photo=new ImageView(this);photo.setAdjustViewBounds(true);photo.setMaxHeight(dp(320));c.addView(photo);
        shoot=action(c,"Ověřit kamery",v->{if(!allowed(Manifest.permission.CAMERA))requestPermissions(new String[]{Manifest.permission.CAMERA},1);else listCameras();});
        LinearLayout g=group(list);label(g,"Poloha stanoviště",19,TEXT);
        location=label(g,"GPS se spustí na vyžádání. Nejlépe funguje venku.",15,MUTED);
        locate=action(g,"Změřit polohu",v->{if(locating)stopGps();else if(allowed(Manifest.permission.ACCESS_FINE_LOCATION))startGps();else requestPermissions(new String[]{Manifest.permission.ACCESS_COARSE_LOCATION,Manifest.permission.ACCESS_FINE_LOCATION},2);});
        panes=new LinearLayout[]{u,usbPane,m,c,g,led};
        selectTab(0);
        FrameLayout root=new FrameLayout(this);
        field=new Field(this);root.addView(field.cloud);root.addView(field);root.addView(scroll);
        scroll.setVisibility(View.GONE);setContentView(root);
        IntentFilter filter=new IntentFilter(USB);filter.addAction(UsbManager.ACTION_USB_DEVICE_ATTACHED);filter.addAction(UsbManager.ACTION_USB_DEVICE_DETACHED);
        if(Build.VERSION.SDK_INT>=33)registerReceiver(events,filter,Context.RECEIVER_NOT_EXPORTED);else registerReceiver(events,filter);
    }
    void diagnostics(boolean show){
        if(field.running())return;
        releaseMotor();clearPath.setChecked(false);
        field.cloud.setVisibility(show?View.GONE:View.VISIBLE);
        field.setVisibility(show?View.GONE:View.VISIBLE);
        scroll.setVisibility(show?View.VISIBLE:View.GONE);
        if(!show){rgbRequest=0;field.refresh();stopGps();closeCamera();}
    }
    @Override public void onBackPressed(){
        if(field.running()){field.cancel("Přerušeno");return;}
        if(scroll.getVisibility()==View.VISIBLE){diagnostics(false);return;}
        super.onBackPressed();
    }
    protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if((request==71 || request==72) && result==RESULT_OK && data!=null && data.getData()!=null)field.write(data.getData(),request==72);
    }
    public void onResume(){
        super.onResume();active=true;detect();accel.reset();gyro.reset();
        field.clock.run();powerTick.run();autoUsb();
        tilt.reset();horizon.invalidate();
        for(int type:new int[]{1,4}){
            Sensor s=sensors.getDefaultSensor(type);
            if(s==null||!sensors.registerListener(this,s,SensorManager.SENSOR_DELAY_GAME)){
                (type==1?accel:gyro).hz="chybí";
                if(type==1)level.setText("Akcelerometr není dostupný.");
            }
        }
        updateRates();
        if(allowed(Manifest.permission.CAMERA)&&lenses.getChildCount()==0)listCameras();
    }
    public void onPause(){
        field.removeCallbacks(field.clock);ui.removeCallbacks(powerTick);
        active=false;sensors.unregisterListener(this);stopGps();closeCamera();stopUsb();super.onPause();
    }
    public void onDestroy(){unregisterReceiver(events);ui.removeCallbacksAndMessages(null);super.onDestroy();}
    public void onRequestPermissionsResult(int code,String[] p,int[] result){
        super.onRequestPermissionsResult(code,p,result);
        if(code==1){
            if(allowed(Manifest.permission.CAMERA))listCameras();else cameraInfo.setText("Přístup ke kameře je vypnutý.");
        }else if(code==2){
            if(allowed(Manifest.permission.ACCESS_FINE_LOCATION))startGps();else location.setText("Pro test GPS povol přesnou polohu.");
        }
    }
    void updateRates(){rates.setText("Akcelerometr  "+accel.hz+"   ·   Gyroskop  "+gyro.hz);}
    Button[] modeButtons;
    void setMode(boolean vertical){
        upright=vertical;
        getPreferences(0).edit().putBoolean("upright",vertical).apply();
        for(int i=0;i<2;i++){
            boolean selected=vertical==(i==0);
            Button b=modeButtons[i];
            b.setSelected(selected);b.setBackground(panel(selected?MINT:BG));b.setTextColor(selected?BG:TEXT);
        }
        tilt.reset();horizon.invalidate();
        level.setTextColor(MUTED);
        level.setText(vertical?"Postav telefon USB dolů.":"Polož telefon displejem vzhůru.");
    }
    long lastFrame;
    public void onSensorChanged(SensorEvent e){
        if(e.sensor.getType()==4){gyro.tick(e.timestamp);if(accel.start==0)updateRates();return;}
        accel.tick(e.timestamp);
        float x=e.values[0],y=e.values[1],z=e.values[2];
        int rot=upright?0:getWindowManager().getDefaultDisplay().getRotation();
        float a=new float[]{x,-y,-x,y}[rot],b=upright?-z:new float[]{y,x,-y,-x}[rot];
        float up=upright?y:z;
        tilt.sample(e.timestamp,a,b,up);
        if(e.timestamp-lastFrame<33000000L)return;
        lastFrame=e.timestamp;updateRates();
        horizon.invalidate();
        String hint=upright?"Postav telefon USB dolů.":"Otoč displej nahoru.";
        level.setTextColor(!tilt.ready()?MUTED:tilt.aligned()?MINT:GOLD);
        level.setText(!tilt.ready()?hint:String.format(Locale.getDefault(),"Bok %+.1f°   Sklon %+.1f°",tilt.side(),tilt.slope()));
    }
    public void onAccuracyChanged(Sensor s,int value){}
    class Horizon extends View {
        Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
        Horizon(){super(Main.this);}
        protected void onDraw(Canvas c){
            float r=Math.min(getWidth(),getHeight())*.44f;
            c.translate(getWidth()/2f,getHeight()/2f);
            pen.setStyle(Paint.Style.STROKE);pen.setStrokeWidth(dp(1));pen.setColor(0xff477080);
            for(float q:new float[]{.25f,.5f,1})c.drawCircle(0,0,r*q,pen);
            c.drawLine(-r*1.25f,0,r*1.25f,0,pen);c.drawLine(0,-r,0,r,pen);
            pen.setColor(MINT);
            c.drawCircle(0,0,dp(7)+r/(float)Tilt.RANGE,pen);
            if(!tilt.ready())return;
            float x=(float)-tilt.side(),y=(float)tilt.slope();
            float scale=(float)Math.min(r/Tilt.RANGE,(r-dp(7))/Math.max(.001,Math.hypot(x,y)));
            pen.setStyle(Paint.Style.FILL);pen.setColor(tilt.aligned()?MINT:GOLD);
            c.drawCircle(x*scale,y*scale,dp(7),pen);
        }
    }
    UsbDevice esp(){
        for(UsbDevice d:usb.getDeviceList().values())if(d.getVendorId()==0x303a&&d.getProductId()==0x1001)return d;
        return null;
    }
    void autoUsb(){
        UsbDevice d=esp();
        if(active && !manualDisconnect && !reading && d!=null && usb.hasPermission(d))testUsb(true);
    }
    void detect(){
        clearPath.setChecked(false);
        releaseMotor();
        connect.setEnabled(true);connect.setVisibility(View.VISIBLE);
        boolean found=esp()!=null;
        motor.setEnabled(false);motor.setAlpha(.45f);motion.invalidate();
        motorInfo.setVisibility(View.GONE);
        rgb.setEnabled(false);rgb.setText("Test RGB · čekám na USB");rgb.setTextColor(MUTED);
        usbState.setText(found?"XIAO · připraveno k připojení":"XIAO · odpojeno");
        live.setVisibility(View.VISIBLE);
        live.setText("Připojit USB");live.setBackground(panel(MINT));
        link.setTextColor(found?MINT:MUTED);
        link.setText(found?"XIAO nalezeno":"Připoj XIAO přes USB OTG.");
        connect.setText(found?"Test příjmu · 3 s":"Znovu vyhledat");
    }
    BroadcastReceiver events=new BroadcastReceiver(){
        public void onReceive(Context c,Intent i){
            if(USB.equals(i.getAction())){
                UsbDevice d=esp();
                if(d!=null&&usb.hasPermission(d)){
                    if(active)testUsb(continuous);else link.setText("USB povoleno. Spusť test příjmu.");
                }else{link.setText("Přístup k USB nebyl povolen.");field.toast(link.getText().toString());}
            }else{
                UsbDevice changed=i.getParcelableExtra(UsbManager.EXTRA_DEVICE);
                if(changed==null || changed.getVendorId()!=0x303a || changed.getProductId()!=0x1001)return;
                stopUsb();manualDisconnect=false;detect();autoUsb();
            }
        }
    };
    void bindHold(Button b,int id){
        b.setFilterTouchesWhenObscured(true);
        b.setOnTouchListener((v,e)->{
            if(e.getActionMasked()==MotionEvent.ACTION_DOWN){
                if(id==1 && !reading)return false;
                long now=SystemClock.elapsedRealtime();
                if(now<rgbWait || sweep.rgb(now)>0 || pressedAt!=0 || now-releasedAt<350 || !motorReady() || !hasWindowFocus() ||
                   !sweep.idle(now) || (id!=1 && (!clearPath.isChecked() || !sweep.turns(now))))return true;
                command=id;pressedAt=now;acknowledged=false;
                b.setPressed(true);
                if(id!=1)b.setBackground(panel(0xff805023));
                sendHold.run();
            }else if(pressedAt!=0 && (e.getActionMasked()!=MotionEvent.ACTION_MOVE ||
                    e.getX()<0 || e.getY()<0 || e.getX()>=v.getWidth() || e.getY()>=v.getHeight())){
                releaseMotor();
            }
            return reading;
        });
    }
    void turnControls(){
        boolean supported=motorReady() && sweep.turns(SystemClock.elapsedRealtime());
        if(!supported && clearPath.isChecked())clearPath.setChecked(false);
        clearPath.setEnabled(supported && pressedAt==0);
        for(int i=0;i<turns.length;i++){
            boolean allow=supported && clearPath.isChecked() && (pressedAt==0 || command==i+2);
            turns[i].setEnabled(allow);turns[i].setAlpha(allow?1:.63f);
        }
    }
    boolean motorReady(){
        return active && reading && continuous && canWrite && sweep.motorReady(SystemClock.elapsedRealtime());
    }
    void releaseMotor(){
        holdUntil=0;
        if(pressedAt!=0)releasedAt=SystemClock.elapsedRealtime();
        pressedAt=0;ui.removeCallbacks(sendHold);
        if(command!=1){
            Button b=turns[command-2];b.setPressed(false);b.setBackground(panel(BG));
        }
        command=1;
        turnControls();
        motor.setPressed(false);motor.setBackground(panel(0xff204353));motor.setTextColor(TEXT);
        motor.setText("Krátký test · 20 impulzů");
    }
    public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(!focused && motor!=null){
            clearPath.setChecked(false);
            releaseMotor();
            if(field!=null && field.running())field.cancel("Aplikace mimo popředí");
        }
    }
    final Runnable sendHold=new Runnable(){
        public void run(){
            long now=SystemClock.elapsedRealtime(),age=now-pressedAt;
            if(command!=1){
                if(!sweep.matchesTurn(command,now) || !clearPath.isChecked()){releaseMotor();return;}
                if(!sweep.idle(now))acknowledged=true;
                if((acknowledged && sweep.idle(now)) || (!acknowledged && age>=2500)){
                    releaseMotor();return;
                }
            }
            long timeout=command==1?2200:command<4?11000:19000;
            if(!motorReady() || !hasWindowFocus() || age>=timeout || (holdUntil!=0 && now>=holdUntil)){
                releaseMotor();return;
            }
            if(holdUntil==0 && command==1){motor.setBackground(panel(GOLD));motor.setTextColor(BG);}
            holdUntil=now+90;
            if(command==1)motor.setText(age<1500?"Drž pro start · puštěním zrušíš":"Pusť pro zastavení");
            ui.postDelayed(this,35);
        }
    };
    void refreshLog(){
        long now=SystemClock.elapsedRealtime();
        if(reading && continuous){
            usbState.setText(sweep.device(now)+"   ·   "+(sweep.fresh(now)?"S9 živě":"S9 bez dat"));
            motion.invalidate();
            int channel=sweep.rgb(now);
            if(channel>0)rgbWait=0;
            boolean canTest=pressedAt==0 && motorReady() && sweep.canTestRgb(now) && now>=rgbWait;
            rgb.setEnabled(canTest);
            rgb.setTextColor(channel>0?inks[channel]:canTest?TEXT:MUTED);
            rgb.setText(channel>0?colors[channel]:now<rgbWait?"Čekám na XIAO":
                channel<0?"Test RGB · vyžaduje FW RGB":!sweep.fresh(now)?"Test RGB · čekám na S9":
                sweep.scan!=null && sweep.scan.stage==Scan.Stage.PARTIAL?"RGB · nejdřív zvol Nový sken":"Test RGB");
            motorInfo.setVisibility(View.VISIBLE);
            turnControls();
            motorInfo.setText(sweep.motorStatus(now)+(sweep.turns(now)?"":" · úhly vyžadují FW 0.4.0"));
            motor.setEnabled(motorReady());motor.setAlpha(motor.isEnabled()?1:.5f);
            if(pressedAt==0)motor.setText("Krátký test · 20 impulzů");
        }
        if(tab!=1)return;
        radar.update(now);telemetry.setText((reading?"":"Zastaveno · ")+sweep.status(now));
        String text=log.tail(hex);
        output.setText(text.isEmpty()?(reading?"Čekám na data…":"Bez dat"):text);
        stats.setText(log.stats(SystemClock.elapsedRealtime())+(hex?"   ·   HEX":"   ·   UTF-8"));
        format.setText(hex?"Zobrazit text":"Zobrazit HEX");
        terminal.post(()->terminal.scrollTo(0,output.getHeight()));
    }
    final Runnable tick=new Runnable(){
        public void run(){
            if(reading&&continuous){
                if(scroll.getVisibility()==View.VISIBLE)refreshLog();
                ui.postDelayed(this,250);
            }
        }
    };
    void stopUsb(){
        clearPath.setChecked(false);rgbRequest=rgbWait=0;
        usbEpoch++;
        canWrite=false;releaseMotor();
        if(field.running())field.cancel("Spojení přerušeno");
        if(!reading)return;
        reading=false;ui.removeCallbacks(tick);
        if(continuous)refreshLog();
        if(active){detect();link.setText("Příjem zastaven.");}
    }
    void testUsb(boolean stream){
        if(reading||!active)return;
        manualDisconnect=false;continuous=stream;
        UsbDevice d=esp();
        if(d==null){detect();field.toast(link.getText().toString());return;}
        if(!usb.hasPermission(d)){
            usb.requestPermission(d,PendingIntent.getBroadcast(this,1,new Intent(USB).setPackage(getPackageName()),PendingIntent.FLAG_IMMUTABLE));return;
        }
        reading=true;int token=++usbEpoch;
        motor.setEnabled(false);motor.setAlpha(.5f);
        console.setVisibility(stream?View.VISIBLE:View.GONE);
        live.setText("Odpojit USB");live.setVisibility(tab==1?View.VISIBLE:View.GONE);live.setBackground(panel(GOLD));
        if(stream){log.clear(SystemClock.elapsedRealtime());sweep.clear();tick.run();}
        link.setText("Příjem USB");connect.setVisibility(View.GONE);
        new Thread(()->{
            String result;
            try{result=read(d,token,stream);}catch(Exception ex){result="USB není dostupné. Zkus desku znovu připojit.";}
            final String message=result;
            ui.post(()->{if(token==usbEpoch){stopUsb();link.setText(message);}});
        }).start();
    }
    String read(UsbDevice d,int token,boolean stream){
        UsbDeviceConnection conn=usb.openDevice(d);
        if(conn==null)return "USB nelze otevřít.";
        try{
            for(int i=0;i<d.getInterfaceCount();i++){
                UsbInterface face=d.getInterface(i);
                if(face.getInterfaceClass()!=UsbConstants.USB_CLASS_CDC_DATA)continue;
                UsbEndpoint out=null;
                for(int j=0;j<face.getEndpointCount();j++){
                    UsbEndpoint candidate=face.getEndpoint(j);
                    if(candidate.getDirection()==UsbConstants.USB_DIR_OUT && candidate.getType()==UsbConstants.USB_ENDPOINT_XFER_BULK)out=candidate;
                }
                for(int j=0;j<face.getEndpointCount();j++){
                    UsbEndpoint ep=face.getEndpoint(j);
                    if(ep.getDirection()!=UsbConstants.USB_DIR_IN||ep.getType()!=UsbConstants.USB_ENDPOINT_XFER_BULK)continue;
                    if(!conn.claimInterface(face,false))return "USB rozhraní je obsazené.";
                    try{
                        long end=SystemClock.elapsedRealtime()+3000;int count=0;
                        byte[] buffer=new byte[ep.getMaxPacketSize()];
                        long checked=SystemClock.elapsedRealtime();
                        byte[] hold={'J','O','G','1','\n'},stop={'S','T','O','P','\n'};
                        boolean sending=false;
                        long lastWrite=0,lastLight=0;
                        byte[] light=new byte[1];
                        if(token==usbEpoch)canWrite=stream && out!=null;
                        while(token==usbEpoch&&(stream||SystemClock.elapsedRealtime()<end)){
                            long now=SystemClock.elapsedRealtime();
                            boolean request=stream && out!=null && now<holdUntil && sweep.motorReady(now);
                            if(request!=sending || (request && now-lastWrite>=35)){
                                if(request){
                                    int id=command;
                                    if(now>=holdUntil || (sending && now-lastWrite>=110) ||
                                       (sending && hold[3]!='0'+id)){
                                        conn.bulkTransfer(out,stop,stop.length,30);
                                        return "Přerušené držení";
                                    }
                                    hold[3]=(byte)('0'+id);
                                }
                                byte[] msg=request?hold:stop;
                                if(conn.bulkTransfer(out,msg,msg.length,30)!=msg.length)return "Zápis na USB selhal. Zkus znovu.";
                                sending=request;lastWrite=now;
                            }else if(stream && out!=null && !sending && rgbRequest!=0){
                                long deadline=rgbRequest;
                                rgbRequest=0;
                                if(now<deadline && sweep.canTestRgb(now)){
                                    light[0]=(byte)0xb0;
                                    conn.bulkTransfer(out,light,1,10);
                                }
                            }else if(stream && out!=null && !sending && now-lastLight>=250){
                                lastLight=now;
                                int status=sweep.light(now);
                                if(status!=0){
                                    light[0]=(byte)status;
                                    // Best effort, only between jogs. Never queue LED writes while driving.
                                    conn.bulkTransfer(out,light,1,10);
                                }
                            }
                            int n=conn.bulkTransfer(ep,buffer,buffer.length,stream?18:150);
                            if(n>0){
                                if(stream){
                                    if(token==usbEpoch){
                                        log.append(buffer,n);
                                        sweep.feed(buffer,n,SystemClock.elapsedRealtime());
                                    }
                                }
                                else count+=n;
                            }else{
                                // Android also returns -1 on a normal read timeout.
                                if(SystemClock.elapsedRealtime()-checked>=1000){
                                    if(!d.equals(esp()))return "XIAO odpojeno.";
                                    checked=SystemClock.elapsedRealtime();
                                }
                                if(!stream)SystemClock.sleep(10);
                            }
                        }
                        if(sending)conn.bulkTransfer(out,stop,stop.length,30);
                        if(stream)return "Příjem zastaven.";
                        return count>0?"Přijato "+count+" B za 3 s.":"USB otevřeno. Za 3 s nepřišla data. Firmware může mlčet.";
                    }finally{conn.releaseInterface(face);}
                }
            }
            return "USB nemá čitelný vstup CDC.";
        }finally{conn.close();}
    }
    final Runnable gpsTimeout=()->{if(locating){location.setText("Bez polohy po 60 s. Zkus to venku.");stopGps();}};
    void stopGps(){
        if(!locating)return;
        locating=false;gps.removeUpdates(this);ui.removeCallbacks(gpsTimeout);locate.setText("Změřit polohu");
        if(location.getText().toString().startsWith("Hledám"))location.setText("Hledání zastaveno.");
    }
    void startGps(){
        try{
            if(!gps.isProviderEnabled("gps")){location.setText("Zapni polohu telefonu.");return;}
            gps.requestLocationUpdates("gps",1000,0,this);locating=true;locate.setText("Zastavit");
            location.setText("Hledám satelity · až 60 s");ui.postDelayed(gpsTimeout,60000);
        }catch(Exception e){location.setText("GPS není dostupná.");}
    }
    public void onLocationChanged(Location l){
        location.setText(String.format(Locale.getDefault(),"%.6f°   %.6f°\nOdhad přesnosti ± %.1f m",l.getLatitude(),l.getLongitude(),l.getAccuracy()));stopGps();
    }
    public void onProviderDisabled(String provider){stopGps();location.setText("GPS je vypnutá.");}
    public void onProviderEnabled(String provider){}
    public void onStatusChanged(String provider,int status,Bundle extras){}
    void listCameras(){
        lenses.removeAllViews();
        try{
            for(String id:cameras.getCameraIdList()){
                CameraCharacteristics info=cameras.getCameraCharacteristics(id);
                StreamConfigurationMap map=info.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                Size[] sizes=map==null?null:map.getOutputSizes(ImageFormat.JPEG);
                Integer facing=info.get(CameraCharacteristics.LENS_FACING);
                String side=Objects.equals(facing,1)?"Zadní":Objects.equals(facing,0)?"Přední":"Externí";
                String title=side+"  ·  ID "+id;
                if(sizes==null||sizes.length==0){label(lenses,title+"  ·  bez JPEG",15,MUTED);continue;}
                Arrays.sort(sizes,(a,b)->Long.compare((long)b.getWidth()*b.getHeight(),(long)a.getWidth()*a.getHeight()));
                Size chosen=sizes[sizes.length-1];
                for(Size size:sizes)if(size.getWidth()<=1600){chosen=size;break;}
                final Size frame=chosen;
                boolean clock=Objects.equals(info.get(CameraCharacteristics.SENSOR_INFO_TIMESTAMP_SOURCE),1);
                int angle=info.get(CameraCharacteristics.SENSOR_ORIENTATION);
                action(lenses,"Vyfotit  ·  "+title,v->capture(id,frame,angle,Objects.equals(facing,0)));
                label(lenses,"Max. JPEG "+sizes[0]+"\nČas snímače "+(clock?"sdílí hodiny se senzory":"nemá zaručenou synchronizaci"),15,MUTED);
            }
            cameraInfo.setText(lenses.getChildCount()==0?"Android nenabízí kameru.":"Klepnutím pořídíš testovací snímek do paměti.");
            shoot.setVisibility(lenses.getChildCount()==0?View.VISIBLE:View.GONE);
        }catch(Exception e){cameraInfo.setText("Kamery se nepodařilo načíst.");}
    }
    void closeCamera(){
        camEpoch++;
        if(device!=null){device.close();device=null;}
        if(reader!=null){reader.close();reader=null;}
        if(preview!=null){preview.close();preview=null;}
        if(sampling){sampling=false;cameraInfo.setText("Test ukončen.");}
    }
    void cameraFail(int token){
        if(token!=camEpoch)return;
        closeCamera();cameraInfo.setText("Bez snímku. Zavři ostatní aplikace fotoaparátu a zkus to znovu.");
    }
    void capture(String id,Size size,int angle,boolean front){
        if(sampling||!active)return;
        int token=++camEpoch;
        sampling=true;photo.setImageDrawable(null);cameraInfo.setText("Měřím světlo…");
        ui.postDelayed(()->cameraFail(token),10000);
        int display=getWindowManager().getDefaultDisplay().getRotation()*90;
        try{
            CameraCharacteristics info=cameras.getCameraCharacteristics(id);
            StreamConfigurationMap map=info.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
            android.util.Range<Integer> limits=info.get(CameraCharacteristics.CONTROL_AE_COMPENSATION_RANGE);
            android.util.Rational step=info.get(CameraCharacteristics.CONTROL_AE_COMPENSATION_STEP);
            float unit=step==null?0:step.floatValue();
            int correction=limits!=null&&unit>0?limits.clamp(Math.round((exposure.getProgress()-6)/(3f*unit))):0;
            Size[] choices=map.getOutputSizes(ImageFormat.YUV_420_888);
            Size meter=Collections.min(Arrays.asList(choices),Comparator.comparingInt(s->Math.abs(s.getWidth()-640)+Math.abs(s.getHeight()-480)));
            preview=ImageReader.newInstance(meter.getWidth(),meter.getHeight(),ImageFormat.YUV_420_888,3);
            preview.setOnImageAvailableListener(r->{
                if(token==camEpoch)try(Image ignored=r.acquireLatestImage()){}
            },ui);
            reader=ImageReader.newInstance(size.getWidth(),size.getHeight(),ImageFormat.JPEG,2);
            reader.setOnImageAvailableListener(r->{
                if(token!=camEpoch)return;
                String message;
                try(Image im=r.acquireNextImage()){
                    if(im==null)return;
                    java.nio.ByteBuffer buf=im.getPlanes()[0].getBuffer();
                    byte[] data=new byte[buf.remaining()];buf.get(data);
                    BitmapFactory.Options opts=new BitmapFactory.Options();
                    opts.inSampleSize=1;
                    while(size.getWidth()/opts.inSampleSize>1600)opts.inSampleSize*=2;
                    Bitmap bitmap=BitmapFactory.decodeByteArray(data,0,data.length,opts);
                    Matrix m=new Matrix();m.postRotate((angle+(front?display:-display)+360)%360);
                    photo.setImageBitmap(Bitmap.createBitmap(bitmap,0,0,bitmap.getWidth(),bitmap.getHeight(),m,true));
                    int bright=0,total=0;
                    for(int y=0;y<bitmap.getHeight();y+=5)for(int x=0;x<bitmap.getWidth();x+=5){
                        int rgb=bitmap.getPixel(x,y);
                        if(Color.red(rgb)>=250&&Color.green(rgb)>=250&&Color.blue(rgb)>=250)bright++;
                        total++;
                    }
                    message="ID "+id+"  ·  "+size+String.format(Locale.getDefault(),"  ·  %+.2f EV\nTéměř bílá plocha  %.1f %%",correction*unit,100f*bright/total)
                        +"\nČas snímku  "+im.getTimestamp()+" ns";
                }catch(Exception e){cameraFail(token);return;}
                closeCamera();cameraInfo.setText(message);
            },ui);
            cameras.openCamera(id,new CameraDevice.StateCallback(){
                public void onOpened(CameraDevice d){
                    if(camEpoch!=token){d.close();return;}
                    device=d;
                    try{
                        Surface target=reader.getSurface();
                        Surface metering=preview.getSurface();
                        CaptureRequest.Builder request=d.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
                        request.addTarget(target);
                        CaptureRequest.Builder warm=d.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
                        warm.addTarget(metering);
                        for(CaptureRequest.Builder builder:new CaptureRequest.Builder[]{warm,request}){
                            builder.set(CaptureRequest.CONTROL_AE_MODE,CaptureRequest.CONTROL_AE_MODE_ON);
                            if(unit>0&&limits!=null)builder.set(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION,correction);
                        }
                        d.createCaptureSession(Arrays.asList(metering,target),new CameraCaptureSession.StateCallback(){
                            public void onConfigured(CameraCaptureSession session){
                                if(camEpoch!=token){session.close();return;}
                                try{
                                    session.setRepeatingRequest(warm.build(),new CameraCaptureSession.CaptureCallback(){
                                        int frames,stable;
                                        boolean sent;
                                        public void onCaptureCompleted(CameraCaptureSession s,CaptureRequest req,TotalCaptureResult result){
                                            if(sent||token!=camEpoch)return;
                                            Integer ae=result.get(CaptureResult.CONTROL_AE_STATE);
                                            stable=Objects.equals(ae,CaptureResult.CONTROL_AE_STATE_CONVERGED)?stable+1:0;
                                            frames++;
                                            // Some implementations do not report AE state.
                                            if(frames<8||(stable<3&&frames<30))return;
                                            sent=true;
                                            cameraInfo.setText("Pořizuji snímek…");
                                            try{s.stopRepeating();s.capture(request.build(),null,ui);}
                                            catch(Exception e){cameraFail(token);}
                                        }
                                    },ui);
                                }catch(Exception e){cameraFail(token);}
                            }
                            public void onConfigureFailed(CameraCaptureSession session){cameraFail(token);}
                        },ui);
                    }catch(Exception e){cameraFail(token);}
                }
                public void onDisconnected(CameraDevice d){d.close();cameraFail(token);}
                public void onError(CameraDevice d,int error){d.close();cameraFail(token);}
            },ui);
        }catch(Exception e){cameraFail(token);}
    }
}
