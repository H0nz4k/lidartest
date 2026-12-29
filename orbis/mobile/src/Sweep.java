package cz.hanzhub.orbis.mobile;

import java.util.Arrays;

/** Parse bounded ASCII records across arbitrary USB packet boundaries. */
final class Sweep {
    volatile Scan scan;
    synchronized boolean fresh(long now){return lastFrame>0 && now-lastFrame<800;}
    synchronized boolean scanReady(long now){
        return motorReady(now) && !enabled && ready && lastFrame>0 && now-lastFrame<300 && now-lastReport<1800;
    }
    final int[] mm=new int[720];
    final long[] seen=new long[720];
    private final StringBuilder line=new StringBuilder();
    private boolean discard;
    long lastFrame,lastReport,errors,good,bad,dropped,received;
    long sequence=-1,frames,missing,duplicates,restarts;
    private long previousMicros;
    private String firmware="";
    private final int[] pairs=new int[16];
    String version="";
    int rpm,angle;
    boolean ready;
    private long motorReport,rgbReport;
    private int channel;
    synchronized int rgb(long now){
        return turns(now) && rgbReport>0 && now-rgbReport<1800?channel:-1;
    }
    synchronized boolean canTestRgb(long now){
        return idle(now) && rgb(now)==0 && fresh(now) && (scan==null || scan.stage==Scan.Stage.DONE);
    }
    private int pulses,mode=1;
    synchronized String device(long now){return motorReady(now)?"XIAO · "+firmware:"XIAO · čekám";}
    synchronized float stepAngle(){return pulses*(mode%2==0?-1:1)*360f/3200;}
    synchronized int percent(){return pulses*100/limit(mode);}
    synchronized boolean turns(long now){return motorReady(now) && firmware.equals("0.4.0");}
    synchronized boolean idle(long now){return motorReady(now) && !enabled;}
    synchronized boolean matchesTurn(int id,long now){
        return turns(now) && (!enabled || mode==id);
    }
    static int limit(int command){return command==1?20:command<4?800:1600;}
    private boolean enabled;
    synchronized boolean motorReady(long now){
        return motorReport!=0 && now-motorReport<1800;
    }
    synchronized int light(long now){
        if(!turns(now) && (!firmware.equals("0.3.2") || !motorReady(now)))return 0;
        Scan s=scan;
        if(s==null)return 0xa0;
        switch(s.stage){
            case DONE:return 0xa2;
            case PARTIAL:return s.writeError?0xa4:0xa3;
            default:return 0xa1;
        }
    }
    synchronized boolean offAfter(long when,long now){
        return motorReady(now) && motorReport>when && !enabled;
    }
    synchronized String motorStatus(long now){
        if(!motorReady(now))return "Čekám na stav pohonu";
        String label=mode==1?"":(mode%2==0?"← ":"→ ")+(mode<4?"90°":"180°")+" · ";
        return label+(enabled?"Pohon aktivní":"Pohon vypnutý")+"  ·  "+pulses+" / "+limit(mode)+" impulzů";
    }
    synchronized void clear(){
        rgbReport=0;channel=0;
        motorReport=0;pulses=0;mode=1;enabled=false;
        sequence=-1;frames=missing=duplicates=restarts=previousMicros=0;
        firmware="";
        Arrays.fill(mm,0);Arrays.fill(seen,0);line.setLength(0);discard=false;
        lastFrame=lastReport=errors=good=bad=dropped=received=0;
        version="";ready=false;rpm=angle=0;
    }
    synchronized void feed(byte[] data,int count,long now){
        for(int i=0;i<count;i++){
            int b=data[i];
            if(b=='\n'){
                if(!discard)parse(now);else errors++;
                line.setLength(0);discard=false;
            }else if(b!='\r'&&!discard){
                if(b<32||b>126||line.length()>=160)discard=true;
                else line.append((char)b);
            }
        }
    }
    private static long number(String value,long max){
        long n=Long.parseLong(value);
        if(n<0||n>max)throw new NumberFormatException();
        return n;
    }
    private void parse(long now){
        Scan active=scan;
        String[] parts=line.toString().split(",",-1);
        try{
            if(parts[0].equals("RGB")){
                rgbReport=0;
                if(parts.length!=2)return;
                channel=(int)number(parts[1],3);rgbReport=now;
            }else if(parts[0].equals("FW")){
                motorReport=0;
                if(parts.length!=6 && parts.length!=8)return;
                boolean modern=parts[1].equals("0.4.0");
                if(modern){
                    if(parts.length!=8 || !parts[6].equals("JOG"))return;
                    mode=(int)number(parts[7],5);
                    if(mode<1)return;
                }else{
                    if(parts.length!=6 || !(parts[1].equals("0.3.0") || parts[1].equals("0.3.1") || parts[1].equals("0.3.2")))return;
                    mode=1;
                }
                if(!parts[2].equals("STEP") || !parts[4].equals("EN_LOW"))return;
                firmware=parts[1];
                pulses=(int)number(parts[3],limit(mode));
                enabled=number(parts[5],1)==1;
                motorReport=now;
                if(active!=null){
                    if(enabled && mode!=1)active.stop("Neočekávaný směr pohonu");
                    else active.drive(enabled,pulses,now);
                }
            }else if(parts[0].equals("ORBIS")){
                if(parts.length!=7||!parts[1].equals("0.1.0")){errors++;return;}
                long[] status=new long[5];
                for(int i=0;i<5;i++)status[i]=number(parts[i+2],i==0?1:0xffffffffL);
                version=parts[1];ready=status[0]==1;received=status[1];good=status[2];
                bad=status[3];dropped=status[4];lastReport=now;
            }else if(parts[0].equals("S9")){
                if(parts.length!=12){errors++;return;}
                long seq=number(parts[1],0xffffffffL),micros=number(parts[2],0xffffffffL);
                int speed=(int)number(parts[3],65535);
                for(int i=0;i<8;i++){
                    String p=parts[i+4];int colon=p.indexOf(':');
                    if(colon<1){errors++;return;}
                    pairs[2*i]=(int)number(p.substring(0,colon),35999);
                    pairs[2*i+1]=(int)number(p.substring(colon+1),32767);
                }
                // USB CDC is ordered. Count only gaps bracketed by valid S9 frames.
                boolean gap=false;
                if(sequence>=0){
                    long delta=(seq-sequence)&0xffffffffL;
                    if(delta==0 && micros==previousMicros){duplicates++;return;}
                    gap=delta!=1;
                    if(delta==0 || delta>=0x80000000L){
                        if(active!=null)active.stop("Změna pořadí dat");
                        restarts++;
                        Arrays.fill(seen,0);Arrays.fill(mm,0);
                    }else missing+=delta-1;
                }
                sequence=seq;previousMicros=micros;frames++;
                for(int i=0;i<8;i++){
                    angle=pairs[2*i];int bin=angle/50;
                    mm[bin]=pairs[2*i+1];seen[bin]=now;
                }
                rpm=Math.round(speed/64f);lastFrame=now;
                if(active!=null)active.frame(seq,micros,pairs,now,gap);
            }
        }catch(NumberFormatException e){errors++;}
    }
    synchronized String status(long now){
        if(lastReport==0&&lastFrame==0)return "Čekám na data Orbis Scan…";
        String message=lastFrame>0&&now-lastFrame<1000?"360 S9   ·   "+rpm+" ot/min":
            now-lastReport>2500?"Bez aktuálních dat":!ready?"Chyba UART":
            received==0?"Deska připojena · čekám na S9":"Bez platných rámců S9";
        message+="\nTelefon   "+frames+" rámců  ·  chybí "+missing;
        if(duplicates+restarts>0)message+="\nDuplicity "+duplicates+"  ·  nové řady "+restarts;
        if(lastReport>0)message+="\n"+(motorReady(now)?"FW "+firmware:"USB "+version)+"  ·  "+bad+" vadných z LiDARu\nOd startu desky   "+dropped+" zahozených řádků";
        if(errors>0)message+="\nNeplatné řádky USB   "+errors;
        return message;
    }
}
