package cz.hanzhub.orbis.mobile;

import java.nio.charset.StandardCharsets;

// A fixed-size tail, shared by the reader and the UI. Never queue a task per packet.
final class UsbLog {
    private final byte[] ring=new byte[4096];
    private static final String HEX="0123456789ABCDEF";
    private long total,baseline,at,rate;

    synchronized void clear(long now){
        total=baseline=rate=0;
        at=now;
    }
    synchronized void append(byte[] data,int n){
        for(int i=0;i<n;i++)ring[(int)(total++%ring.length)]=data[i];
    }
    synchronized String stats(long now){
        long elapsed=now-at;
        if(elapsed>=1000){
            rate=(total-baseline)*1000/elapsed;
            at=now;baseline=total;
        }
        return total+" B   ·   "+rate+" B/s";
    }
    String tail(boolean hex){
        byte[] raw;
        synchronized(this){
            int n=(int)Math.min(total,hex?256:ring.length);
            raw=new byte[n];
            int start=(int)((total-n)%ring.length),first=Math.min(n,ring.length-start);
            System.arraycopy(ring,start,raw,0,first);
            System.arraycopy(ring,0,raw,first,n-first);
        }
        if(!hex)return new String(raw,StandardCharsets.UTF_8).replace("\r\n","\n")
            .replace('\r','\n').replaceAll("[\\p{Cntrl}&&[^\\n\\t]]","·");
        StringBuilder text=new StringBuilder(raw.length*3);
        for(int i=0;i<raw.length;i++){
            int b=raw[i]&255;
            if(i>0)text.append(i%8==0?'\n':' ');
            text.append(HEX.charAt(b>>4)).append(HEX.charAt(b&15));
        }
        return text.toString();
    }
}
