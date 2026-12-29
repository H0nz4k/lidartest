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
    synchronized String tail(boolean hex){
        int n=(int)Math.min(total,hex?256:ring.length);
        byte[] raw=new byte[n];
        for(int i=0;i<n;i++)raw[i]=ring[(int)((total-n+i)%ring.length)];
        if(!hex)return new String(raw,StandardCharsets.UTF_8).replace("\r\n","\n")
            .replace('\r','\n').replaceAll("[\\p{Cntrl}&&[^\\n\\t]]","·");
        StringBuilder text=new StringBuilder(n*3);
        for(int i=0;i<n;i++){
            int b=raw[i]&255;
            if(i>0)text.append(i%8==0?'\n':' ');
            text.append(HEX.charAt(b>>4)).append(HEX.charAt(b&15));
        }
        return text.toString();
    }
}
