package cz.hanzhub.orbis.mobile;

import java.io.*;
import java.util.Arrays;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;

public class ScanTest {
    static long seq=0,now=100;
    static void send(Sweep sweep,String text){
        byte[] b=(text+"\n").getBytes(StandardCharsets.US_ASCII);
        sweep.feed(b,b.length,now);
    }
    static void sweep(Sweep sweep,int skip){
        now+=200;
        for(int i=0;i<54;i++){
            StringBuilder line=new StringBuilder("S9,"+(++seq)+","+(now*1000)+",19970");
            for(int j=0;j<8;j++)line.append(",").append((35910+(i*8+j)*90)%36000).append(":1000");
            if(i!=skip)send(sweep,line.toString());
            now+=4;
        }
    }
    public static void main(String[] args)throws Exception{
        File dir=Files.createTempDirectory("orbis-scan").toFile();
        Sweep feed=new Sweep();
        send(feed,"FW,0.3.1,STEP,0,EN_LOW,0");
        assert feed.light(now)==0;
        send(feed,"FW,0.3.2,STEP,0,EN_LOW,0");
        assert feed.light(now)==0xa0 && feed.light(now+2000)==0;
        Scan s=feed.scan=Scan.create(dir,"Zahrada","Za kůlnou",81,now);
        assert feed.light(now)==0xa1;
        sweep(feed,20);
        assert s.slices==0;
        for(int i=0;i<81;i++){
            sweep(feed,-1);
            assert s.slices==i+1 && s.points==400*(i+1);
            if(i==80)break;
            assert s.stage==Scan.Stage.WAIT && !s.arm(now);
            now+=350;
            assert s.arm(now) && !s.arm(now);
            now+=1530;
            send(feed,"FW,0.3.0,STEP,0,EN_LOW,1");
            assert s.stage==Scan.Stage.MOVE && !feed.offAfter(now-1,now);
            now+=410;
            send(feed,"FW,0.3.0,STEP,20,EN_LOW,0");
            assert feed.offAfter(now-1,now) && !feed.offAfter(now,now) && !feed.offAfter(now-1,now+1900);
            assert s.stage==Scan.Stage.SETTLE;
        }
        Scan back=Scan.open(s.file);
        assert back.stage==Scan.Stage.DONE && back.points==32400 && back.name.equals("Za kůlnou");
        assert Arrays.equals(s.xyz,back.xyz);
        assert Math.abs(back.xyz[0]+back.xyz[80*400*3])<.0001;
        ByteArrayOutputStream ply=new ByteArrayOutputStream();
        back.ply(ply);
        assert ply.toString("US-ASCII").contains("element vertex 32400");
        try(RandomAccessFile r=new RandomAccessFile(s.file,"rw")){r.setLength(r.length()-3);}
        back=Scan.open(s.file);
        assert back.stage==Scan.Stage.PARTIAL && back.slices==80;
        ply.reset();back.ply(ply);
        assert ply.toString("US-ASCII").contains("INCOMPLETE");
        s=feed.scan=Scan.create(dir,"Kancelář","Stůl",5,now);
        sweep(feed,-1);now+=400;
        assert s.arm(now);
        s.drive(true,0,now);s.drive(false,3,now+90);
        assert s.stage==Scan.Stage.PARTIAL && Scan.open(s.file).slices==1;
        s=feed.scan=Scan.create(dir,"Kancelář","USB",5,now);
        s.check(now+4000);
        assert !s.live() && !s.arm(now+4500);
        s=feed.scan=Scan.create(dir,"Kancelář","STOP",5,now);
        sweep(feed,-1);s.stop("STOP");sweep(feed,-1);
        assert !s.live() && Scan.open(s.file).slices==1;
        send(feed,"FW,0.3.2,STEP,0,EN_LOW,0");
        assert feed.light(now)==0xa3;
        s.writeError=true;
        assert feed.light(now)==0xa4;
        s=feed.scan=Scan.create(dir,"Kancelář","Řez",1,now);
        sweep(feed,-1);
        assert s.stage==Scan.Stage.DONE && s.points==400 && feed.light(now)==0xa2;
        assert Scan.estimate(5,4,0).equals("bez odhadu");
        assert Scan.estimate(5,4,300).equals("10–12 s");
        assert Scan.estimate(2,2,300).equals("5–6 s");
        ByteArrayOutputStream data=new ByteArrayOutputStream();
        s.bundle(data,"Zahrada","Za kůlnou");
        try(java.util.zip.ZipInputStream zip=new java.util.zip.ZipInputStream(new ByteArrayInputStream(data.toByteArray()))){
            assert zip.getNextEntry().getName().equals("scan.orb");
            assert Arrays.equals(zip.readAllBytes(),Files.readAllBytes(s.file.toPath()));
            assert zip.getNextEntry().getName().equals("scan.ply");
            assert new String(zip.readAllBytes(),StandardCharsets.US_ASCII).contains("element vertex 400");
            assert zip.getNextEntry().getName().equals("metadata.properties");
            java.util.Properties meta=new java.util.Properties();meta.load(new InputStreamReader(zip,"UTF-8"));
            assert s.id.equals(meta.getProperty("id")) && "Za kůlnou".equals(meta.getProperty("name"));
            assert "Zahrada".equals(meta.getProperty("project")) && "Kancelář".equals(Scan.open(s.file).project);
        }
        for(Profile profile:Profile.ALL)assert Profile.parse(profile.encode()).encode().equals(profile.encode());
        try{Profile.parse("X;51;1;0;103");assert false;}catch(IllegalArgumentException expected){}
        Profile custom=new Profile("Kmen",3,10,true,90);
        s=feed.scan=Scan.create(dir,"Test","Profil",1,now,custom);
        sweep(feed,-1);assert s.repeats==1 && s.points==0;
        sweep(feed,-1);sweep(feed,-1);
        assert s.stage==Scan.Stage.DONE && s.points>300;
        Scan restored=Scan.open(s.file);
        assert restored.profile.encode().equals(custom.encode()) && Arrays.equals(s.xyz,restored.xyz);
        File old=new File(dir,"legacy.orb");
        try(DataInputStream in=new DataInputStream(new FileInputStream(s.file));
            DataOutputStream out=new DataOutputStream(new FileOutputStream(old))){
            assert in.readInt()==Scan.V2;out.writeInt(Scan.MAGIC);
            for(int i=0;i<4;i++)out.writeUTF(in.readUTF());
            out.writeInt(in.readInt());in.readUTF();in.transferTo(out);
        }
        assert Scan.open(old).stage==Scan.Stage.DONE && Scan.open(old).profile.offset==103;
        for(File f:dir.listFiles())Files.delete(f.toPath());
        Files.delete(dir.toPath());
        System.out.println("PASS: 81 slices, 32400 points, gap, interrupted jog, timeout, STOP, single slice, PLY, torn record");
    }
}
