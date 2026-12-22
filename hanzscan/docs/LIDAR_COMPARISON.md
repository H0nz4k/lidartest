# ETA Raggio vs 360 S9 – skutečné UART záznamy, 22. 12. 2026

Obě jednotky načteny postupně přes CP2102 na testovacím RPi 3B+,
115200 baud, 8N1, přibližně 10 s na jednotku. S9 se po připojení 5 V
samo roztočilo; uživatel identifikoval modrý TX a potisk +5V.
Pro budoucí montáž samostatný regulovaný zdroj, společná zem, ověřit
úrovně UART i odběr při rozběhu. Nepřipojovat 5 V na UART RX adaptéru.
Plné soubory eta.bin a s9.bin obsahují sken prostoru a zůstávají u uživatele.

| Metrika | ETA Raggio | 360 S9 |
|---|---:|---:|
| Bajty | 88 576 | 93 696 |
| Platné úplné rámce | 1 884 | 2 602 |
| Chyby kontrolního součtu (nalezené hlavičky) | 0 | 0 |
| Délka rámce / počet měření | 47 / 12 | 36 / 8 |
| Všechna měření | 22 608 | 20 816 |
| Vzdálenost platná podle kódování senzoru | 16 170 (71,5 %) | 15 165 (72,9 %) |
| Body/s při délce 10 s (včetně neplatných) | 2 261 | 2 082 |
| RPM z datového pole | 610,0 | 312,2 (raw / 64; odvozeno) |
| RPM z průchodu úhlu / čas 10 s | 608,8 | 311,5 |
| Body / otáčka (z úhlů, přibližně) | 223 | 401 |
| Medián nenulových měření / celá otáčka | 158 | 292 |
| Medián úhlového kroku | 1,62° | 0,90° |
| Nejvzdálenější pozorovaný nenulový bod | 2 408 mm | 2 672 mm |

Nevyvozovat maximální měřicí dosah ani absolutní přesnost z těchto hodnot.
Pro oba skeny není nezávisle doložena totožná geometrie a osvětlení; jednotky
vzdálenosti u S9 vycházejí ze shody protokolu a velikosti měření. Doba 10 s
je parametr odposlechu, ne přesný senzorový čas. Platný rámec ani nenulová
vzdálenost samy nestačí jako důkaz správnosti měření.

## S9: dekódovaný formát

Potisk Wirelss2018/12/13_V2.0, optická deska X1-Mainboard V1.0.1.
Rámec 36 bajtů, little endian:

| Offset | Délka | Význam |
|---|---:|---|
| 0 | 4 | 55 AA 03 08 |
| 4 | 2 | rychlost (raw / 64 odpovídá rpm z pozorovaných otáček) |
| 6 | 2 | start úhlu: ((raw & 0x7fff) - 0x2000) / 64° |
| 8 | 24 | 8 × uint16 vzdálenost + uint8 raw kvalita |
| 32 | 2 | koncový úhel, stejné kódování |
| 34 | 2 | kontrolní součet |

0x8000 je chybějící vzdálenost; úhly se interpolují po kratším kladném
oblouku přes 0°. Kvalita S9 a intenzita ETA nemají stejnou stupnici.
Příbuzný formát je empiricky popsán v
[projektu X-WPFTB](https://github.com/BVLGARISSK/xiaomi-wpftb-lidar/blob/main/docs/protocol.md).
Nejde o doklad totožného hardwaru.

Kontrolní součet ověřen na všech 2 602 úplných rámcích:
pro 17 little-endian uint16 slov prvních 34 B se opakuje
acc = ((acc << 1) + word) & 0xffffffff, od nuly;
výsledek = ((acc & 0x7fff) + (acc >> 15)) & 0x7fff.
Všechny rámce odpovídají. Nejde o známý CRC polynom, ale o empiricky
nalezený kontrolní součet (ne kryptografický). Jednotkový test mění
jeden bit dat a ověřuje vyřazení a resynchronizaci.

## Volba pro HanzScan

S9 je preferovaný kandidát: po jedné rotaci přibližně 1,8× více
bodů v rovině, byť při poloviční rychlosti otáček.
V 91 polohách (180°/2°) cca 36,5 tis. vs 20,3 tis. teoretických měření
při jedné celkové otáčce na polohu. Při podobné scéně cca 26,6 tis.
vs 14,4 tis. nenulových bodů. Výsledek závisí na okolí.
ETA má mírně vyšší datový tok měření za sekundu a fungující C++ dekodér.
S9 je nyní výchozí ve firmware XIAO (SCAN_LIDAR_MODEL 1), ETA je
volitelný (0). C++ dekodér ověřen přehráním obou souborů; živý
provoz na XIAO čeká na hardware. Další dva 60s záznamy S9 venku a ve větším prostoru jsou zpracovány
v [terénní analýze](S9_FIELD_TEST.md): maximum 8,922 m, >=8 m v každé
z 311 úplných otáček většího prostoru. Nezávisle stále otestovat známé
vzdálenosti, světelné podmínky, spotřebu a provoz na boku.

## Reprodukce lokálně

```bash
python3 hanzscan/tools/compare_lidars.py --eta captures/eta.bin --s9 captures/s9.bin
python3 hanzscan/tests/test_compare_lidars.py
g++ -std=c++17 -Ihanzscan/include hanzscan/tests/replay_captures.cpp -o /tmp/hanzscan-replay
/tmp/hanzscan-replay captures/eta.bin captures/s9.bin
```

Volitelně --csv-dir /tmp/hanzscan-compare pro export podkladů
(úhel, vzdálenost, kvalita, číslo rámce; ne hotová XYZ mapa).
