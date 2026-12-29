package cz.hanzhub.orbis.mobile;

final class Profile {
    static final Profile[] ALL={
        new Profile("Živý řez",1,0,false),new Profile("Test",1,5,false),
        new Profile("Rychlý",3,5,false),new Profile("Dílna",6,5,false),
        new Profile("Detail",12,5,false),new Profile("Pozemek",12,10,true),
        new Profile("Strom",18,10,true),new Profile("Kmen",24,5,true),
        new Profile("Střecha",24,20,false),new Profile("Outdoor",20,10,true),
        new Profile("Dřevo · zkouška",6,5,true),new Profile("Dřevo · detail",24,5,true),
        new Profile("Spojovací",4,5,false),new Profile("Zlatý střed",20,5,false),
        new Profile("Maximum Indoor",50,3,false),new Profile("Maximum Outdoor",50,10,true),
        new Profile("Test zdvojení",3,5,false)
    };
    final String name;
    final int turns,mm,offset;
    final boolean outdoor;
    Profile(String name,int turns,int mm,boolean outdoor){this(name,turns,mm,outdoor,103);}
    Profile(String name,int turns,int mm,boolean outdoor,int offset){
        if(turns<1 || turns>50 || mm<0 || mm>100 || Math.abs((long)offset)>180 || outdoor && turns<2)
            throw new IllegalArgumentException();
        this.name=name;this.turns=turns;this.mm=mm;this.outdoor=outdoor;this.offset=offset;
    }
    String encode(){return name+";"+turns+";"+mm+";"+(outdoor?1:0)+";"+offset;}
    static Profile parse(String raw){
        String[] f=raw.split(";");
        if(f.length!=5 || !f[3].matches("[01]"))throw new IllegalArgumentException();
        return new Profile(f[0],Integer.parseInt(f[1]),Integer.parseInt(f[2]),f[3].equals("1"),Integer.parseInt(f[4]));
    }
}
