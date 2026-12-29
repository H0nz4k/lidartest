package cz.hanzhub.orbis.mobile;

import android.app.AlertDialog;
import android.content.*;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.SystemClock;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;

final class Field extends LinearLayout {
    final Main a;
    final File dir;
    final Cloud cloud;
    final TextView power,state,summary,detail,angles,readings;
    final Main.Horizon bubble;
    final Button[] presets=new Button[4];
    final Button start,stop,project,history,tools,home,export;
    final ProgressBar progress;
    final String[] profiles={"Jeden řez · 0°","Kontrola · 9°","Výsek · 45°","Půlkruh · 180°"};
    final int[] targets={1,5,21,81};
    int choice=0;
    String folder;
    Scan current;
    final SharedPreferences labels;
    String title(Scan s){return labels.getString("name."+s.id,s.name);}
    String group(Scan s){return labels.getString("group."+s.id,s.project);}
    long interruptedAt;
    final LinearLayout config,result;
    final Runnable clock=new Runnable(){
        public void run(){refresh();postDelayed(this,150);}
    };
    LinearLayout row(){
        LinearLayout l=new LinearLayout(a);addView(l,new LayoutParams(-1,-2));return l;
    }
    GradientDrawable face(int color){
        GradientDrawable g=a.panel(color);g.setCornerRadius(a.dp(4));return g;
    }
    Button button(LinearLayout l,String text,OnClickListener tap){
        Button b=a.action(l,text,tap);
        LayoutParams lp=new LayoutParams(0,-2,1);lp.setMargins(a.dp(2),a.dp(4),a.dp(2),0);
        b.setLayoutParams(lp);b.setBackgroundResource(android.R.drawable.list_selector_background);b.setTextColor(Main.TEXT);
        b.setPadding(a.dp(4),0,a.dp(4),0);b.setMinHeight(a.dp(48));return b;
    }
    Field(Main activity){
        super(activity);a=activity;labels=a.getPreferences(0);dir=new File(a.getFilesDir(),"scans");
        setOrientation(VERTICAL);setPadding(a.dp(14),0,a.dp(14),a.dp(10));
        setOnApplyWindowInsetsListener((v,i)->{
            v.setPadding(i.getSystemWindowInsetLeft()+a.dp(14),i.getSystemWindowInsetTop(),
                i.getSystemWindowInsetRight()+a.dp(14),i.getSystemWindowInsetBottom()+a.dp(10));return i;
        });
        cloud=new Cloud(a);cloud.demo();
        LinearLayout bar=row();
        ImageView mark=new ImageView(a);
        mark.setImageDrawable(a.getApplicationInfo().loadIcon(a.getPackageManager()));
        bar.addView(mark,new LayoutParams(a.dp(32),a.dp(32)));
        TextView title=a.label(bar,"  Orbis Scan",19,Main.TEXT);
        title.setLayoutParams(new LayoutParams(0,-2,1));
        bar.setGravity(Gravity.CENTER_VERTICAL);
        tools=button(bar,"Diagnostika",v->a.diagnostics(true));
        tools.setLayoutParams(new LayoutParams(-2,-2));
        tools.setTextColor(Main.MUTED);
        rule();
        LinearLayout line=row();
        state=a.label(line,"",13,Main.MUTED);state.setLayoutParams(new LayoutParams(0,-2,1));
        power=a.label(line,"",13,Main.MUTED);power.setLayoutParams(new LayoutParams(-2,-2));
        state.setTypeface(Typeface.MONOSPACE);
        LinearLayout instruments=row();
        instruments.setGravity(Gravity.CENTER_VERTICAL);
        readings=a.label(instruments,"",15,Main.TEXT);
        readings.setTypeface(Typeface.MONOSPACE);
        readings.setLayoutParams(new LayoutParams(0,-2,1));
        angles=a.label(instruments,"",13,Main.MUTED);
        angles.setTypeface(Typeface.MONOSPACE);
        angles.setLayoutParams(new LayoutParams(-2,-2));
        bubble=a.new Horizon();
        bubble.setContentDescription("Přepnout vodováhu mezi polohou na výšku a na stole");
        bubble.setOnClickListener(v->{if(!running())a.setMode(!a.upright);});
        instruments.addView(bubble,new LayoutParams(a.dp(72),a.dp(64)));
        View space=new View(a);addView(space,new LayoutParams(-1,0,1));
        space.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->cloud.bounds(t,b));
        LinearLayout nav=row();
        folder=a.getPreferences(0).getString("project","Zahrada");
        project=button(nav,folder+"  ›",v->projects());
        project.setTextColor(Main.MINT);project.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        project.setSingleLine();project.setEllipsize(android.text.TextUtils.TruncateAt.END);
        home=button(nav,"Celý pohled",v->cloud.reset());
        history=button(nav,"Záznamy",v->archive());
        rule();
        config=row();
        config.setBackgroundColor(0xbb0e2531);
        String[] shortNames={"1 řez","9°","45°","180°"};
        for(int i=0;i<4;i++){
            int index=i;
            presets[i]=button(config,shortNames[i],v->{choice=index;profileText();refresh();});
            presets[i].setContentDescription(profiles[i]);
        }
        profileText();
        result=row();
        button(result,"Nový sken",v->{current=null;a.sweep.scan=null;cloud.demo();refresh();});
        button(result,"Upravit",v->edit());
        export=button(result,"Export",v->new AlertDialog.Builder(a).setTitle("Export")
            .setItems(new String[]{"PLY · body","ZIP · originál, PLY a údaje"},(d,i)->export(i==1)).show());
        summary=a.label(this,"",15,Main.TEXT);summary.setSingleLine();summary.setTypeface(Typeface.MONOSPACE);
        progress=new ProgressBar(a,null,android.R.attr.progressBarStyleHorizontal);
        progress.setProgressTintList(android.content.res.ColorStateList.valueOf(Main.MINT));
        addView(progress,new LayoutParams(-1,a.dp(10)));
        detail=a.label(this,"",13,Main.MUTED);
        LinearLayout dock=row();
        start=button(dock,"Připojit USB",v->start());
        start.setTextColor(Main.BG);start.setBackground(face(Main.MINT));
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
        stop.setBackground(face(0xff401f29));
        stop.setTextColor(0xffffd9df);stop.setLayoutParams(new LayoutParams(a.dp(92),-1));
        refresh();
    }
    void rule(){
        View line=new View(a);line.setBackgroundColor(0x66406979);addView(line,new LayoutParams(-1,a.dp(1)));
    }
    void profileText(){
        for(int i=0;i<presets.length;i++){
            presets[i].setSelected(i==choice);
            presets[i].setBackground(face(i==choice?0xff235045:0));
            presets[i].setTextColor(i==choice?Main.MINT:Main.MUTED);
        }
    }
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
        stop.setVisibility(run?VISIBLE:GONE);
        project.setEnabled(current==null);bubble.setEnabled(!run);
        history.setAlpha(run?.4f:1f);tools.setAlpha(run?.4f:1f);
        if(current!=null)project.setText(group(current));
        else project.setText(folder+"  ›");
        start.setVisibility(finished?GONE:VISIBLE);
        ((View)stop.getParent()).setVisibility(finished?GONE:VISIBLE);
        boolean connected=a.reading && a.continuous && a.sweep.motorReady(now);
        boolean fresh=connected && a.sweep.fresh(now);
        state.setText(fresh?"USB  /  360 S9":connected?"USB  /  čekám na S9":
            a.reading?"USB  /  čekám na XIAO":"USB  /  odpojeno");
        state.setTextColor(fresh?Main.MINT:Main.MUTED);
        int rpm;
        synchronized(a.sweep){
            rpm=fresh?a.sweep.rpm:0;
            readings.setText(fresh?a.sweep.rpm+" ot/min\n"+a.sweep.frames+" rámců":"— ot/min\n— rámců");
        }
        bubble.invalidate();
        angles.setTextColor(a.tilt.aligned()?Main.MINT:Main.MUTED);
        angles.setText(a.tilt.ready()?String.format(Locale.getDefault(),"X %+.1f°\nY %+.1f°",a.tilt.side(),a.tilt.slope()):
            a.upright?"USB dolů":"Na stůl");
        summary.setVisibility(current==null?GONE:VISIBLE);
        progress.setVisibility(current==null?GONE:VISIBLE);
        if(current==null){
            if(getVisibility()==VISIBLE){
                if(connected && a.sweep.fresh(now))cloud.preview(a.sweep,now);
                else cloud.demo();
            }

            detail.setText(choice==0?"1 řez bez pohybu osy":targets[choice]+" řezů · "+Scan.estimate(targets[choice],targets[choice]-1,rpm)+" bez pauz");
            start.setText(a.reading?(ready()?"Spustit sken":"Čekám na skener"):"Připojit USB");
            start.setEnabled(!a.reading || ready());start.setAlpha(start.isEnabled()?1f:.6f);return;
        }
        cloud.show(current);
        progress.setMax(current.target);progress.setProgress(current.slices);
        summary.setText((100*current.slices/current.target)+" %   "+current.slices+"/"+current.target+"   "+title(current));
        export.setEnabled(current.points>0);
        if(finished){
            String motor="";
            if(current.stage==Scan.Stage.PARTIAL && current==a.sweep.scan && current.target>1){
                if(interruptedAt==0)interruptedAt=now;
                motor=a.reading && a.sweep.offAfter(interruptedAt,now)?
                    " · XIAO hlásí vypnutí":" · vypnutí neověřeno";
            }
            detail.setText((current.stage==Scan.Stage.DONE?"Uloženo v telefonu":"Neúplné · "+current.reason+motor)+"\n"+current.stamp);
            return;
        }
        boolean wait=current.stage==Scan.Stage.WAIT;
        start.setEnabled((current.canArm(now) && ready()) || a.pressedAt!=0);
        start.setAlpha(start.isEnabled()?1f:.6f);
        start.setText(wait?"Posun · drž 2 s":current.stage==Scan.Stage.ARM?"Drž až do konce":current.stage==Scan.Stage.MOVE?"Posun · drž dál":"Snímám…");
        detail.setText(wait?"Další posun 2,25° · "+Scan.estimate(current.target-current.slices,current.target-current.slices,rpm)+" bez pauz":current.stage==Scan.Stage.MOVE?
            "Pohyb · puštěním přerušíš posun":"Čekám na celý řez");
    }
    void start(){
        if(!a.reading){a.testUsb(true);return;}
        if(!ready() || current!=null)return;
        EditText input=new EditText(a);input.setSingleLine();input.setHint("Název skenu");
        input.setText("Sken "+new java.text.SimpleDateFormat("HH.mm.ss",Locale.ROOT).format(new Date()));
        input.selectAll();
        new AlertDialog.Builder(a).setTitle(folder+" / "+profiles[choice]).setView(input)
            .setMessage(choice==0?"Uložit jednu otáčku bez pohybu osy?":
                "Volná dráha a 3 200 imp./ot.? Posun jen při držení.")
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
    void edit(){
        Scan s=current;
        LinearLayout form=new LinearLayout(a);form.setOrientation(VERTICAL);
        form.setPadding(a.dp(18),0,a.dp(18),0);
        a.label(form,"Název",13,Main.MUTED);
        EditText name=new EditText(a);name.setSingleLine();name.setText(title(s));form.addView(name);
        a.label(form,"Projekt",13,Main.MUTED);
        AutoCompleteTextView proj=new AutoCompleteTextView(a);proj.setSingleLine();proj.setText(group(s));
        TreeSet<String> names=new TreeSet<>(labels.getStringSet("projects",Collections.singleton("Zahrada")));
        proj.setAdapter(new ArrayAdapter<String>(a,android.R.layout.simple_list_item_1,new ArrayList<>(names)));
        proj.setOnClickListener(v->proj.showDropDown());form.addView(proj);
        new AlertDialog.Builder(a).setTitle("Upravit záznam").setView(form).setNegativeButton("Zrušit",null)
            .setPositiveButton("Uložit",(d,i)->{
                String n=name.getText().toString().trim(),g=proj.getText().toString().trim();
                if(n.isEmpty() || n.length()>60 || g.isEmpty() || g.length()>32){toast("Název 1–60 znaků, projekt 1–32.");return;}
                names.add(g);
                labels.edit().putString("name."+s.id,n).putString("group."+s.id,g).putStringSet("projects",names).apply();
                refresh();
            }).show();
    }
    void archive(){
        File[] files=dir.listFiles((d,n)->n.endsWith(".orb"));
        if(files==null || files.length==0){toast("V telefonu zatím nejsou žádné skeny.");return;}
        Arrays.sort(files,(x,y)->Long.compare(y.lastModified(),x.lastModified()));
        String[] titles=new String[files.length];
        for(int i=0;i<files.length;i++){
            try(DataInputStream in=new DataInputStream(new BufferedInputStream(new FileInputStream(files[i])))){
                if(in.readInt()!=Scan.MAGIC)throw new IOException();
                String id=in.readUTF();
                titles[i]=labels.getString("group."+id,in.readUTF())+" / "+labels.getString("name."+id,in.readUTF())+"\n"+in.readUTF();
            }catch(IOException ex){titles[i]="Nečitelný záznam";}
        }
        new AlertDialog.Builder(a).setTitle("Skeny v telefonu").setItems(titles,(d,i)->{
            try{current=Scan.open(files[i]);refresh();}catch(IOException ex){toast("Záznam nelze otevřít.");}
        }).show();
    }
    void export(boolean zip){
        Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(zip?"application/zip":"application/octet-stream")
            .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,"Orbis-"+current.id+(current.stage==Scan.Stage.DONE?"":"-NEUPLNY")+(zip?".zip":".ply"));
        a.startActivityForResult(intent,zip?72:71);
    }
    void write(android.net.Uri uri,boolean zip){
        Scan s=current;
        if(s==null || s.live()){toast("Otevři záznam znovu.");return;}
        new Thread(()->{
            try{
                try(OutputStream out=a.getContentResolver().openOutputStream(uri,"wt")){
                    if(out==null)throw new IOException();
                    if(zip)s.bundle(out,group(s),title(s));else s.ply(out);
                }
                post(()->toast(zip?"ZIP uložen":"PLY uložen"));
            }catch(Exception e){post(()->toast("Export selhal."));}
        }).start();
    }
    void toast(String msg){Toast.makeText(a,msg,Toast.LENGTH_SHORT).show();}
}
