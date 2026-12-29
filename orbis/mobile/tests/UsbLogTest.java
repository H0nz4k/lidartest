package cz.hanzhub.orbis.mobile;

import java.nio.charset.StandardCharsets;

public class UsbLogTest {
    public static void main(String[] args){
        UsbLog log=new UsbLog();
        log.clear(5000);
        byte[] text="Čau\r\n".getBytes(StandardCharsets.UTF_8);
        log.append(text,1);
        byte[] rest=java.util.Arrays.copyOfRange(text,1,text.length);
        log.append(rest,rest.length);
        assert log.tail(false).equals("Čau\n");
        assert log.tail(true).equals("C4 8C 61 75 0D 0A");
        assert log.stats(6000).equals("6 B   ·   6 B/s");
        assert log.stats(7000).equals("6 B   ·   0 B/s");
        log.clear(7000);
        assert log.tail(false).isEmpty();
        byte[] packet=new byte[64];
        java.util.Arrays.fill(packet,(byte)'x');
        for(int i=0;i<180;i++)log.append(packet,64);
        log.append(new byte[]{0,-1,42},2);
        assert log.tail(true).endsWith("78 00 FF");
        assert log.tail(true).split("\n").length==32;
        assert log.tail(false).length()==4096;
        assert log.stats(8000).equals("11522 B   ·   11522 B/s");
        System.out.println("PASS: UTF-8, HEX, clear, rate, idle, wrap, partial packet");
    }
}
