# Kontrolní seznam prvního spuštění

## RPi 3B+ – samostatný bench

- [x] Uživatel ověřil pohyb US-17HS4023 s HW-134A (A4988), DIP a plynulým rozjezdem/brzděním na RPi 3B+.
- [ ] Ověřit konečnou VREF, jmenovitý proud, teplotu, skutečný úhel a zátěž; samotný úspěšný pohyb není kalibrace.
- [ ] Připojit a ověřit MPU-6050 přes I²C; poté synchronizace s polohou motoru a S9.

Postup: [RPI_BENCH.md](RPI_BENCH.md). Níže jsou stále samostatné podmínky pro oživení **XIAO** a mechaniky.

- [ ] Změřit napájení 5 V S9 a skutečný modrý TX LiDARu a ověřit
  3,3V kompatibilitu. Použít bezpečné stolní napájení; ověřit odběr
  při rozběhu, data a stabilitu při poloze na boku.
- [ ] Před bateriovým provozem ověřit stav BYD 4S, funkční ochranu,
  mapování konektoru i polaritu, DC pojistku/vypínače, buck 5V/3A
  a špičkové napětí VMOT. Zatím nenabíjet mimo původní ověřený
  systém; postup [POWER_4S.md](POWER_4S.md).
- [ ] Se samostatnou regulovanou 5V větví (bez motorové větve) ověřit
  5 V pod rozběhovou zátěží S9, výstup pohotovosti a práci Wi-Fi.
  Teprve po ověření ochran připojit společnou bateriovou větev.
- [ ] S odpojeným VMOT nahrát výchozí firmware. Připojit se k AP
  a ověřit počítadlo rámců s platným kontrolním součtem a otáčky, model 360 S9. Na motoru nesmí
  vzniknout pohyb, `motion=false`.
- [ ] Zapojit NC koncové spínače; v UI obě uzavřená kontaktová vedení
  musí hlásit bezpečný stav. Každý ručně otevřít a odpojit jeho vodič:
  limit musí přejít do nebezpečného stavu. Zkontrolovat, že start selže.
- [ ] Ověřit US-17HS4023 (zejména jmenovitý proud a 1,8°), páry cívek,
  skutečný driver a nastavit proud, mikrostepy a napájení dle dokumentace.
- [ ] Ověřit **externí** EN pull-up, VMOT kondenzátor, jištění,
  mechanické dorazy/vedení kabelů, funkci fyzického vypínače.
- [ ] Připojit tlačítko D10 a RGB D6 dle HARDWARE.md. S odpojeným
  VMOT ověřit LED, NC limity, stisk i dlouhé držení při bootu
  (nesmí vzniknout start). Ověřit bílou/zamčeno a červenou při limitu.
- [ ] Bez připojeného LiDARu a/nebo při otevřeném limitu musí start
  selhat i po odemčení.
- [ ] Vytvořit lokální ignorovaný konfigurační soubor. Příklad:

```cpp
// include/config_local.h: příklad, hodnoty upravit podle skutečné mechaniky
#pragma once
#define SCAN_LIDAR_MODEL 1 // 360 S9, pro ETA použij 0
#define SCAN_MOTION_ENABLED 1
#define SCAN_AP_PASSWORD "ZMEN-na-vlastni-heslo"
#define SCAN_STEPS_PER_REV 3200L
#define SCAN_ARC_DEG 10
#define SCAN_INCREMENT_DEG 2
#define SCAN_DIR_HIGH 1
// #define SCAN_MPU_ENABLED 1 // jen ověřené 3.3V I2C
```

- [ ] Nahrát nový firmware se stále vypnutým VMOT. Ručně nastavit
  vyváženou osu na nulu; okolí volné. Ověřit dostupnost vypínače.
  Zapnout VMOT, potvrdit ruční nulu, zahájit první **10°** scan.
- [ ] Vyzkoušet fyzický START: po ruční nule stisk bez povolení
  nesmí vyvolat pohyb. Z webu povolit START (zelená stálá), stisknout
  tlačítko; web musí převzít tentýž scan od prvního řezu. Při zavření
  stránky čekat alespoň 3 s a ověřit, že START nepovolí. Ověřit
  zrušení povolení, odpojení Wi-Fi a opakovaný stisk (STOP/červená).
  Každý nový test po STOP vyžaduje novou ruční nulu.
- [ ] Ověřit správný směr, žádné ztracené kroky, skutečné natočení,
  pevnost a kabely. Při chybě fyzicky vypnout motor, opravit
  `SCAN_DIR_HIGH` / `SCAN_STEPS_PER_REV` a znovu kalibrovat.
- [ ] Zastavit přes UI a fyzicky vyzkoušet STOP; otevření každého
  spínače, ztráta dat UART (bez přepojování napájených signálů),
  odpojení prohlížeče během řezu musí skončit bez dalšího skenu.
  Webové STOP má síťovou latenci, není bezpečnostní vypínač.
- [ ] Porovnat PLY s známým předmětem, ověřit výšku a orientaci os,
  kalibrovat offset. Teprve poté zvýšit ARC na 180° a opakovat.
- [ ] Fyzické výsledky, motor/driver a změřený dosah zapsat do repozitáře.

Nový sken vždy vyžaduje ruční nastavení nuly,
motor je po skončení bez přídržného proudu. Při závadě se automaticky
nerozjíždí. Při nedokončeném scan uložit již načtené PLY jako partial.
