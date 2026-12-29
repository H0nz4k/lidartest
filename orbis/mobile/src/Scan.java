package cz.hanzhub.orbis.mobile;

import java.io.*;
import java.util.*;
import java.util.zip.*;
import java.text.SimpleDateFormat;

/** A record contains only complete, stationary revolutions. Angles are estimated from STEP. */
final class Scan {
    enum Stage { SETTLE, COLLECT, WAIT, ARM, MOVE, DONE, PARTIAL }
    static final int MAGIC=0x4f524201, V2=MAGIC+1, MAX=1024;
    final String project,name,stamp,id;
    final int target;
    Profile profile=Profile.ALL[0];
    volatile int repeats;
    private final int[] sums=new int[720],hits=new int[720],last=new int[720];
    final File file;
    final float[] xyz;
    volatile int points,slices;
    volatile Stage stage;
    volatile boolean writeError;
    volatile String reason="";
    private final int[] samples=new int[MAX*2];
    private int count,prev=-1;
    private long since,firstSeq,firstMicros;
    private boolean started;
    private FileOutputStream stream;
    private DataOutputStream out;

    private Scan(File f,String id,String project,String name,String stamp,int target){
        if(target<1 || target>81)throw new IllegalArgumentException();
        this.file=f;this.id=id;this.project=project;this.name=name;this.stamp=stamp;this.target=target;
        xyz=new float[target*MAX*3];
    }
    static Scan create(File dir,String project,String name,int target,long now) throws IOException {
        return create(dir,project,name,target,now,Profile.ALL[0]);
    }
    static Scan create(File dir,String project,String name,int target,long now,Profile profile) throws IOException {
        if(!dir.isDirectory() && !dir.mkdirs())throw new IOException();
        if(dir.getUsableSpace()<8L*1024*1024)throw new IOException("space");
        String id=UUID.randomUUID().toString();
        String stamp=new SimpleDateFormat("yyyy-MM-dd HH:mm:ss XXX",Locale.ROOT).format(new Date());
        File f=new File(dir,id+".orb");
        if(!f.createNewFile())throw new IOException();
        Scan s=new Scan(f,id,project,name,stamp,target);
        try{
            s.stream=new FileOutputStream(f);
            s.out=new DataOutputStream(new BufferedOutputStream(s.stream));
            s.profile=profile;s.out.writeInt(V2);s.out.writeUTF(id);s.out.writeUTF(project);s.out.writeUTF(name);
            s.out.writeUTF(stamp);s.out.writeInt(target);s.out.writeUTF(profile.encode());s.sync();
            s.stage=Stage.SETTLE;s.since=now;
            return s;
        }catch(IOException e){s.close();throw e;}
    }
    private void sync() throws IOException {out.flush();stream.getFD().sync();}
    private void close(){
        try{if(out!=null)out.close();}catch(IOException e){writeError=true;reason="Chyba uzavření souboru";stage=Stage.PARTIAL;}
        out=null;
    }
    boolean live(){return stage!=Stage.DONE && stage!=Stage.PARTIAL;}
    synchronized void stop(String why){
        if(!live())return;
        reason=why;stage=Stage.PARTIAL;close();
    }
    synchronized boolean canArm(long now){return stage==Stage.WAIT && now-since>=300;}
    synchronized boolean arm(long now){
        if(!canArm(now))return false;
        stage=Stage.ARM;since=now;return true;
    }
    synchronized void drive(boolean enabled,int pulses,long now){
        if(!live())return;
        if(stage==Stage.ARM && enabled && pulses==0){stage=Stage.MOVE;since=now;return;}
        if(stage==Stage.MOVE && !enabled){
            if(pulses!=20){stop("Nedokončený posun");return;}
            stage=Stage.SETTLE;since=now;return;
        }
        if(enabled && stage!=Stage.MOVE)stop("Neočekávaný pohyb");
    }
    synchronized void check(long now){
        if(!live() || stage==Stage.WAIT)return;
        if(now-since>3500+(stage==Stage.COLLECT?profile.turns*500:0))stop(stage==Stage.MOVE || stage==Stage.ARM?
            "Posun nepotvrzen":"Chybí souvislá otáčka");
    }
    synchronized void frame(long seq,long micros,int[] pairs,long now,boolean gap){
        if(stage==Stage.SETTLE && now-since>=150){stage=Stage.COLLECT;prev=-1;started=false;count=0;}
        if(stage!=Stage.COLLECT)return;
        if(gap){prev=-1;started=false;count=0;}
        for(int i=0;i<16;i+=2){
            int a=pairs[i],mm=pairs[i+1];
            if(prev>=0 && (a-prev+36000)%36000>600){started=false;count=0;}
            if(prev>30000 && a<6000){
                if(started && count>=32 && complete()){
                    save(now);return;
                }
                started=true;count=0;if(repeats==0){firstSeq=seq;firstMicros=micros;}
            }
            prev=a;
            if(started && mm!=0){
                if(count>=MAX){stop("Přetečení řezu");return;}
                samples[count*2]=a;samples[count*2+1]=mm;count++;
            }
        }
    }
    private boolean complete(){
        if(profile.turns==1)return true;
        for(int i=0;i<count;i++){
            int b=samples[2*i]/50;
            if(last[b]==repeats+1)continue;
            last[b]=repeats+1;sums[b]+=samples[2*i+1];hits[b]++;
        }
        if(++repeats<profile.turns)return false;
        count=0;
        for(int b=0;b<720;b++){
            if(hits[b]>=(profile.outdoor?profile.turns/2+1:1)){
                samples[2*count]=b*50+25;samples[2*count+1]=sums[b]/hits[b];count++;
            }
            sums[b]=hits[b]=last[b]=0;
        }
        repeats=0;
        if(count==0){stop("Chybí opakované odrazy");return false;}
        return true;
    }
    private void save(long now){
        try{
            ByteArrayOutputStream bytes=new ByteArrayOutputStream();
            DataOutputStream row=new DataOutputStream(bytes);
            row.writeInt(slices);row.writeLong(firstSeq);row.writeLong(firstMicros);
            for(int i=0;i<count*2;i++)row.writeShort(samples[i]);
            byte[] data=bytes.toByteArray();CRC32 crc=new CRC32();crc.update(data);
            out.writeInt(data.length);out.write(data);out.writeInt((int)crc.getValue());sync();
            projectSlice();since=now;
            if(slices==target){stage=Stage.DONE;close();}
            else stage=Stage.WAIT;
        }catch(IOException e){writeError=true;stop("Chyba zápisu do telefonu");}
    }
    private void projectSlice(){
        double yaw=Math.PI*slices/80.0;
        HashSet<Long> cells=new HashSet<>();
        for(int i=0;i<count;i++){
            double theta=Math.toRadians(samples[2*i]/100.0+profile.offset);
            double distance=samples[2*i+1]*.001,r=distance*Math.cos(theta);
            xyz[points*3]=(float)(r*Math.cos(yaw));
            xyz[points*3+1]=(float)(r*Math.sin(yaw));
            xyz[points*3+2]=(float)(distance*Math.sin(theta));
            if(profile.mm>0){
                long key=0;
                for(int j=0;j<3;j++)key=key*200000+(long)Math.floor(xyz[points*3+j]*1000/profile.mm);
                if(!cells.add(key))continue;
            }
            points++;
        }
        slices++;
    }
    static Scan open(File f) throws IOException{
        try(DataInputStream in=new DataInputStream(new BufferedInputStream(new FileInputStream(f)))){
            int version=in.readInt();if(version!=MAGIC && version!=V2)throw new IOException();
            String id=in.readUTF(),p=in.readUTF(),n=in.readUTF(),time=in.readUTF();
            int target=in.readInt();
            if(target<1 || target>81)throw new IOException();
            Scan s=new Scan(f,id,p,n,time,target);
            if(version==V2){
                try{s.profile=Profile.parse(in.readUTF());}catch(IllegalArgumentException ex){throw new IOException(ex);}
            }
            s.stage=Stage.PARTIAL;s.reason="Neúplný záznam";
            try{
                while(s.slices<s.target){
                    int len=in.readInt();
                    if(len<24 || len>20+4*MAX || len%4!=0)return s;
                    byte[] data=new byte[len];in.readFully(data);
                    CRC32 crc=new CRC32();crc.update(data);
                    if(in.readInt()!=(int)crc.getValue())return s;
                    DataInputStream row=new DataInputStream(new ByteArrayInputStream(data));
                    if(row.readInt()!=s.slices)return s;
                    row.readLong();row.readLong();
                    s.count=(len-20)/4;
                    for(int i=0;i<s.count*2;i++)s.samples[i]=row.readUnsignedShort();
                    s.projectSlice();
                }
                s.stage=Stage.DONE;s.reason="";
            }catch(EOFException cut){/* Preserve all verified records before a torn write. */}
            return s;
        }
    }
    static String estimate(int rows,int moves,int rpm){
        return estimate(rows,moves,rpm,1);
    }
    static String estimate(int rows,int moves,int rpm,int turns){
        if(rpm<=0 || rows<=0 || moves<0)return "bez odhadu";
        double turn=60.0/rpm;
        // JOG1 hold + drive + minimum rearm. Deliberate user pauses are not timed.
        double base=moves*2.2+rows*(.15+(turns-1)*turn);
        int low=(int)Math.floor(base+rows*turn);
        int high=(int)Math.ceil(base+rows*2*turn);
        return low<1?"do "+high+" s":low+"–"+high+" s";
    }
    void bundle(OutputStream dst,String projectLabel,String scanLabel)throws IOException{
        if(live() || points==0)throw new IOException();
        try(ZipOutputStream zip=new ZipOutputStream(dst)){
            zip.putNextEntry(new ZipEntry("scan.orb"));
            try(FileInputStream in=new FileInputStream(file)){
                byte[] buf=new byte[8192];
                for(int n;(n=in.read(buf))>0;)zip.write(buf,0,n);
            }
            zip.closeEntry();
            zip.putNextEntry(new ZipEntry("scan.ply"));ply(zip);zip.closeEntry();
            zip.putNextEntry(new ZipEntry("metadata.properties"));
            Properties meta=new Properties();
            meta.setProperty("id",id);meta.setProperty("project",projectLabel);
            meta.setProperty("name",scanLabel);meta.setProperty("time",stamp);
            meta.setProperty("state",stage.name());meta.setProperty("slices",Integer.toString(slices));
            meta.setProperty("target",Integer.toString(target));meta.setProperty("points",Integer.toString(points));
            meta.setProperty("profile",profile.encode());
            meta.store(new OutputStreamWriter(zip,"UTF-8"),"Orbis Scan UTF-8");zip.closeEntry();
        }
    }
    void ply(OutputStream dst)throws IOException{
        if(live() || points==0)throw new IOException();
        BufferedWriter w=new BufferedWriter(new OutputStreamWriter(dst,"US-ASCII"));
        w.write("ply\nformat ascii 1.0\ncomment Orbis Scan "+id+" "+(stage==Stage.DONE?"complete":"INCOMPLETE")+
            "\ncomment meters estimated yaw 3200 steps per revolution theta_offset "+profile.offset+" deg\nelement vertex "+points+
            "\nproperty float x\nproperty float y\nproperty float z\nend_header\n");
        for(int i=0;i<points*3;i+=3)w.write(xyz[i]+" "+xyz[i+1]+" "+xyz[i+2]+"\n");
        w.flush();
    }
}
