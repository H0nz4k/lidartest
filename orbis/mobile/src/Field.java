package cz.hanzhub.orbis.mobile;

import android.app.AlertDialog;
import android.content.*;
import android.os.SystemClock;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;

final class Field extends LinearLayout {
    final Main a;
    final File dir;
    final Cloud cloud;
    final TextView state,summary,detail;
    final Button start,stop,project,profile,history,tools,home,export;
    final ProgressBar progress;
    final String[] profiles={"Jeden řez · 0°","Kontrola · 9°","Výsek · 45°","Půlkruh · 180°"};
    final int[] targets={1,5,21,81};
    int choice=0;
    String folder;
    Scan current;
    long interruptedAt;
    final LinearLayout config,result;
    final Runnable clock=new Runnable(){
        public void run(){refresh();postDelayed(this,150);}
    };
    LinearLayout row(){
        LinearLayout l=new LinearLayout(a);addView(l,new LayoutParams(-1,-2));return l;
    }
    Button button(LinearLayout l,String text,OnClickListener tap){
        Button b=a.action(l,text,tap);
        LayoutParams lp=new LayoutParams(0,-2,1);lp.setMargins(a.dp(2),a.dp(4),a.dp(2),0);
        b.setLayoutParams(lp);b.setBackground(a.panel(Main.PANEL));b.setTextColor(Main.TEXT);
        b.setPadding(a.dp(4),0,a.dp(4),0);b.setMinHeight(a.dp(48));return b;
    }
    Field(Main activity){
        super(activity);a=activity;dir=new File(a.getFilesDir(),"scans");
        setOrientation(VERTICAL);setBackgroundColor(Main.BG);
        setOnApplyWindowInsetsListener((v,i)->{
            v.setPadding(i.getSystemWindowInsetLeft()+a.dp(12),i.getSystemWindowInsetTop()+a.dp(6),
                i.getSystemWindowInsetRight()+a.dp(12),i.getSystemWindowInsetBottom()+a.dp(10));return i;
        });
        LinearLayout bar=row();
        TextView title=a.label(bar,"Orbis Scan",19,Main.MINT);
        title.setLayoutParams(new LayoutParams(0,-2,1));
        bar.setGravity(Gravity.CENTER_VERTICAL);
        tools=button(bar,"Diagnostika",v->a.diagnostics(true));
        state=a.label(this,"",15,Main.MUTED);
        cloud=new Cloud(a);cloud.demo();addView(cloud,new LayoutParams(-1,0,1));
        LinearLayout nav=row();
        home=button(nav,"Celý pohled",v->cloud.reset());
        history=button(nav,"Záznamy",v->archive());
        config=row();
        folder=a.getPreferences(0).getString("project","Zahrada");
        project=button(config,folder+"  ›",v->projects());
        project.setSingleLine();project.setEllipsize(android.text.TextUtils.TruncateAt.END);
        profile=button(config,profiles[choice],v->new AlertDialog.Builder(a).setTitle("Profil · posun po 2,25°")
            .setItems(profiles,(dialog,i)->{choice=i;profileText();}).show());
        result=row();
        button(result,"Nový sken",v->{current=null;a.sweep.scan=null;cloud.demo();refresh();});
        export=button(result,"Export PLY",v->export());
        summary=a.label(this,"",15,Main.TEXT);
        progress=new ProgressBar(a,null,android.R.attr.progressBarStyleHorizontal);
        progress.setProgressTintList(android.content.res.ColorStateList.valueOf(Main.MINT));
        addView(progress,new LayoutParams(-1,a.dp(10)));
        detail=a.label(this,"",15,Main.MUTED);
        LinearLayout dock=row();
        start=button(dock,"Připojit USB",v->start());
        start.setTextColor(Main.BG);start.setBackground(a.panel(Main.MINT));
        start.setFilterTouchesWhenObscured(true);
        start.setOnTouchListener((v,e)->{
            if(!running())return false;
            if(e.getActionMasked()==MotionEvent.ACTION_DOWN){
                if(current.stage==Scan.Stage.WAIT && ready() && a.hasWindowFocus() &&
                   current.arm(SystemClock.elapsedRealtime())){
                    a.pressedAt=SystemClock.elapsedRealtime();a.sendHold.run();
                }
            }else if(e.getActionMasked()!=MotionEvent.ACTION_MOVE || e.getX()<0 ||
                     e.getY()<0 || e.getX()>=v.getWidth() || e.getY()>=v.getHeight()){
                a.releaseMotor();
            }
            return true;
        });
        stop=button(dock,"STOP",v->cancel("Záznam ukončen"));
        stop.setBackground(a.panel(0xffa02c40));
        stop.setLayoutParams(new LayoutParams(a.dp(92),-1));
        refresh();
    }
    void profileText(){profile.setText(profiles[choice]);refresh();}
    boolean running(){return current!=null && current.live();}
    boolean ready(){return a.motorReady() && a.sweep.scanReady(SystemClock.elapsedRealtime());}
    void cancel(String reason){
        a.releaseMotor();
        if(running())current.stop(reason);
        refresh();
    }
    void refresh(){
        long now=SystemClock.elapsedRealtime();
        if(running()){
            current.check(now);
            if(!a.motorReady() || !a.sweep.fresh(now))current.stop("USB nebo LiDAR bez dat");
        }
        boolean run=running(),finished=current!=null && !run;
        if(a.pressedAt!=0 && getVisibility()==VISIBLE &&
           (!run || (current.stage!=Scan.Stage.ARM && current.stage!=Scan.Stage.MOVE)))a.releaseMotor();
        if(run || current==null)interruptedAt=0;
        setKeepScreenOn(run);
        config.setVisibility(current==null?VISIBLE:GONE);result.setVisibility(finished?VISIBLE:GONE);
        history.setEnabled(!run);tools.setEnabled(!run);stop.setEnabled(run);
        stop.setAlpha(run?1:.55f);start.setVisibility(finished?GONE:VISIBLE);
        ((View)stop.getParent()).setVisibility(finished?GONE:VISIBLE);
        boolean connected=a.reading && a.continuous && a.sweep.motorReady(now);
        state.setText(connected?(a.sweep.fresh(now)?"USB připojeno  ·  360 S9":"USB připojeno  ·  čekám na S9"):
            a.reading?"Čekám na data XIAO":"USB bez spojení  ·  TEST 0.5.0");
        state.setTextColor(connected?Main.MINT:Main.MUTED);
        progress.setVisibility(current==null?GONE:VISIBLE);
        if(current==null){
            if(getVisibility()==VISIBLE){
                if(connected && a.sweep.fresh(now))cloud.preview(a.sweep,now);
                else cloud.demo();
            }
            summary.setText("Nový sken  /  "+targets[choice]+" "+(choice==0?"řez":"řezů")+"  ·  uložení v telefonu");
            detail.setText(choice==0?"Bez pohybu motoru · 1 otáčka S9":"20 impulzů na posun · ruční potvrzení každého řezu");
            start.setText(a.reading?(ready()?"Nový sken":"Čekám na skener"):"Připojit USB");
            start.setEnabled(!a.reading || ready());start.setAlpha(start.isEnabled()?1f:.6f);return;
        }
        cloud.show(current);
        progress.setMax(current.target);progress.setProgress(current.slices);
        summary.setText(current.name+"  ·  "+current.slices+" / "+current.target+"  ·  "+(100*current.slices/current.target)+" %");
        export.setEnabled(current.points>0);
        if(finished){
            String motor="";
            if(current.stage==Scan.Stage.PARTIAL && current==a.sweep.scan && current.target>1){
                if(interruptedAt==0)interruptedAt=now;
                motor=a.reading && a.sweep.offAfter(interruptedAt,now)?
                    " · XIAO hlásí vypnutí":" · vypnutí neověřeno";
            }
            detail.setText((current.stage==Scan.Stage.DONE?"Uloženo v telefonu":"Neúplné · "+current.reason+motor)+"\n"+current.project+"  ·  "+current.stamp);
            return;
        }
        boolean wait=current.stage==Scan.Stage.WAIT;
        start.setEnabled((current.canArm(now) && ready()) || a.pressedAt!=0);
        start.setAlpha(start.isEnabled()?1f:.6f);
        start.setText(wait?"Posun · drž 2 s":current.stage==Scan.Stage.ARM?"Drž až do konce":current.stage==Scan.Stage.MOVE?"Posun · drž dál":"Snímám…");
        detail.setText(wait?"Řez uložen · další posun odhadem 2,25°":current.stage==Scan.Stage.MOVE?
            "Pohyb · puštěním přerušíš posun":"Ukládám jen souvislé otáčky S9");
    }
    void start(){
        if(!a.reading){a.testUsb(true);return;}
        if(!ready() || current!=null)return;
        EditText input=new EditText(a);input.setSingleLine();input.setHint("Název skenu");
        input.setText("Sken "+new java.text.SimpleDateFormat("HH.mm.ss",Locale.ROOT).format(new Date()));
        input.selectAll();
        new AlertDialog.Builder(a).setTitle(folder+" / "+profiles[choice]).setView(input)
            .setMessage(choice==0?"Uložit jednu otáčku bez pohybu osy?":
                "Ověř volnou dráhu, vypínač pohonu a 3 200 impulzů na otáčku. Každý posun vyžaduje podržení. Počáteční poloha je 0°. Úhel je odhad bez enkodéru.")
            .setNegativeButton("Zrušit",null).setPositiveButton("Spustit sken",(dialog,i)->{
                if(!ready() || current!=null){toast("Skener není připravený.");return;}
                String n=input.getText().toString().trim();
                if(n.isEmpty() || n.length()>60){toast("Zadej název do 60 znaků.");return;}
                try{
                    current=Scan.create(dir,folder,n,targets[choice],SystemClock.elapsedRealtime());
                    a.sweep.scan=current;refresh();
                }catch(IOException ex){toast("Zápis není možný. Zkontroluj volné místo (8 MB).");}
            }).show();
    }
    void projects(){
        TreeSet<String> names=new TreeSet<>(a.getPreferences(0).getStringSet("projects",Collections.singleton("Zahrada")));
        List<String> options=new ArrayList<>(names);options.add("+ Nový projekt");
        new AlertDialog.Builder(a).setTitle("Projekt").setItems(options.toArray(new String[0]),(d,i)->{
            if(i<names.size()){choose(options.get(i),names);return;}
            EditText input=new EditText(a);input.setSingleLine();
            new AlertDialog.Builder(a).setTitle("Název projektu").setView(input).setNegativeButton("Zrušit",null)
                .setPositiveButton("Vytvořit",(dlg,j)->choose(input.getText().toString().trim(),names)).show();
        }).show();
    }
    void choose(String p,Set<String> names){
        if(p.isEmpty() || p.length()>32){toast("Zadej název do 32 znaků.");return;}
        folder=p;names.add(p);project.setText(p+"  ›");
        a.getPreferences(0).edit().putString("project",p).putStringSet("projects",names).apply();
    }
    void archive(){
        File[] files=dir.listFiles((d,n)->n.endsWith(".orb"));
        if(files==null || files.length==0){toast("V telefonu zatím nejsou žádné skeny.");return;}
        Arrays.sort(files,(x,y)->Long.compare(y.lastModified(),x.lastModified()));
        String[] titles=new String[files.length];
        for(int i=0;i<files.length;i++){
            try(DataInputStream in=new DataInputStream(new BufferedInputStream(new FileInputStream(files[i])))){
                if(in.readInt()!=Scan.MAGIC)throw new IOException();
                in.readUTF();titles[i]=in.readUTF()+" / "+in.readUTF()+"\n"+in.readUTF();
            }catch(IOException ex){titles[i]="Nečitelný záznam";}
        }
        new AlertDialog.Builder(a).setTitle("Skeny v telefonu").setItems(titles,(d,i)->{
            try{current=Scan.open(files[i]);refresh();}catch(IOException ex){toast("Záznam nelze otevřít.");}
        }).show();
    }
    void export(){
        Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/octet-stream")
            .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,"Orbis-"+current.id+(current.stage==Scan.Stage.DONE?"":"-NEUPLNY")+".ply");
        a.startActivityForResult(intent,71);
    }
    void write(android.net.Uri uri){
        Scan s=current;
        if(s==null || s.live()){toast("Otevři záznam znovu.");return;}
        new Thread(()->{
            try{
                try(OutputStream out=a.getContentResolver().openOutputStream(uri,"wt")){
                    if(out==null)throw new IOException();
                    s.ply(out);
                }
                post(()->toast("PLY uložený."));
            }catch(Exception e){post(()->toast("Export selhal."));}
        }).start();
    }
    void toast(String msg){Toast.makeText(a,msg,Toast.LENGTH_SHORT).show();}
}
