# Ověření HanzScan v1 – 2026-12-22

| Kontrola | Výsledek |
|---|---|
| C++ host test na skutečném 47B rámci ETA z 12. 11. | PASS: CRC, úhly, vzdálenost, intenzita, resynchronizace |
| Syntetická otáčka | PASS: sběr celé otáčky, odmítnutí nulových vzdáleností, limit kapacity |
| Absolutní cíle krokového motoru | PASS: 0°, 180° a zkrácený koncový krok |
| JavaScript | PASS: XYZ, offset, znaménko, demo, PLY, kontrola syntaxe |
| PlatformIO / seeed_xiao_esp32s3 / espressif32 6.10.0 | PASS, firmware.bin vytvořen |
| Překlad s motorem odemčeným, 10° rozsahem a MPU zapnutým | PASS, bez flashování na skutečné HW |
| Finální překlad výchozí zamčené konfigurace | PASS: RAM 51 264 / 327 680 B (15,6 %), flash 752 725 / 3 342 336 B (22,5 %) |
| Interakce webu v reálném Chromium | NEOVĚŘENO: chyběl spustitelný prohlížeč, stažení testovacího prohlížeče nebylo povoleno |
| Fyzický rozběh, kalibrace a bezpečnostní zkoušky | ČEKÁ NA HW podle COMMISSIONING.md |
| 360 S9 | ČEKÁ NA IDENTIFIKACI MODULU |

Nahrání do XIAO, pohyb motoru a fyzické skenování nebyly provedeny.
Testy: `bash tests/run.sh`. Build: `pio run`. Testovací konfigurace
s povoleným pohybem byla použita pouze pro build a není v repozitáři.
Výchozí stav má `SCAN_MOTION_ENABLED 0`. Komunikace ETA UART je dříve
ověřená na RPi4, ale nová elektroinstalace s XIAO nikoli.

Kód v1 používá relativní kroky druhé osy (ne absolutní enkodér);
mechanické rozměry a proud motoru jsou otevřené. Po prvním oživení
zaznamenej výsledky zkoušek, skutečný typ motoru/driveru a rozsah do
tohoto dokumentu. Nespojuj výsledky offline testů s ověřením zařízení.

## Revize motoru a ovládacího panelu – 2026-12-22

| Kontrola | Výsledek |
|---|---|
| US-17HS4023, přímá osa, 1/16 (3200 impulzů/otáčku) | Host test absolutních cílů PASS; fyzický úhel a přesný proud motoru čekají na ověření |
| Tlačítko NO, držení při bootu, debounce a opakovaný stisk | PASS (host C++) |
| Arm ticket: výslovné povolení, obnova, vypršení, odebrání, odpojení, přetečení millis | PASS (host C++) |
| RGB stav a konflikt priorit (limit/chyba, sken, zámek) | PASS (host C++) |
| Web: povolení/obnova/zrušení/vypršení, převzetí prvního řezu po fyzickém START a ACK | PASS (Node VM se simulovaným API a DOM; ne skutečný prohlížeč) |
| PlatformIO ESP32-S3, výchozí zamčený pohyb, panel zapnutý | PASS (RAM 51 752 B, flash 766 961 B) |
| PlatformIO ESP32-S3, povolený pohyb 10°, MPU zapnuto, panel zapnutý | PASS |
| Vodiče, proudový limit, LED, START/STOP, sken na živém HW | NEOVĚŘENO – provést COMMISSIONING.md |

Testovací config_local.h byl po buildu odstraněn; v Gitu je výchozí
zamčený firmware. Fyzický STOP je softwarový, nezávislý na webovém
klientovi, ale nikoli na funkčnosti MCU; vypínač VMOT zůstává nutný.

## Revize S9 + přenosné napájení BYD 4S – 2026-12-22

| Kontrola | Výsledek |
|---|---|
| C++ S9 fixture, 8 bodů, checksum, neplatná vzdálenost, průchod úhlu přes nulu, resync, volba modelu | PASS |
| C++ přehrání skutečného S9 93 696 B z RPi | PASS: 2 602 rámců / 0 chybných, 20 816 měření, 15 165 nenulových, max. 298 návratů v zachycené otáčce |
| C++ přehrání skutečného ETA 88 576 B z RPi | PASS: 1 884 rámců / 0 chybných, 22 608 měření, 16 170 nenulových |
| Python dekodér obou modelů a test korupce | PASS |
| Dřívější mechanika, ovládací panel, web, geometrie, PLY | PASS host testy, Node VM, kontrola syntaxe |
| XIAO PlatformIO – výchozí S9, zamčený pohyb | PASS; RAM 51 752 B (15,8 %), flash 767 565 B (23,0 %) |
| XIAO PlatformIO – S9, odemčený 10° pohyb + MPU | PASS bez flashování |
| XIAO PlatformIO – alternativní ETA, zamčený | PASS bez flashování |
| Konektor baterie, ochrana 4S, buck, odběr a nabíjení | ČEKÁ NA HW; návrh POWER_4S.md není ověřená nabíječka/BMS |
| S9 na XIAO, provoz na boku, kalibrace a venkovní dosah | ČEKÁ NA HW |

Replay v C++ znovu aktivuje sběr celé otáčky po každém dokončení
(nutný nový průchod nulou jako ve firmware), nepotlačuje neplatný
bod před informací o úhlu. Maximální počet nenulových bodů je v limitu
1024. Celé odposlechy zůstávají u uživatele a nejsou v Gitu.
Reprodukce v LIDAR_COMPARISON.md. Lokální testovací config odstraněn;
finální přeložená konfigurace má opět výchozí S9 a pohyb zakázaný.

## S9 terénní odposlechy z RPi – 22. 12. 2026

| Kontrola | Výsledek |
|---|---|
| S9 outdoor 562 944 B | PASS Python + C++: 15 636 rámců, 125 088 měření, 86 635 návratů, max 8 665 mm, 0 odmítnutých |
| S9 large 563 200 B | PASS Python + C++: 15 644 rámců, 125 152 měření, 40 042 návratů, max 8 922 mm, 0 odmítnutých |
| S9 terénní metriky, kvantily, prahy, complete-turn, MAD | PASS hostitelské testy |
| Skutečný fyzický maximální dosah a absolutní přesnost | NEOVĚŘENO, chybí referenční vzdálenost a podmínky |
| XIAO, krokový motor, bateriová ochrana a terénní 3D sken | ČEKÁ NA HW |

Podrobnosti v [S9_FIELD_TEST.md](S9_FIELD_TEST.md). Bez změn firmware.
Surové snímky nebyly publikovány; jen agregované výsledky bez souřadnic.

## RPi 3B+ – motorový bench 24. 12. 2026

| Kontrola | Výsledek |
|---|---|
| HW-134A A4988, R100, USB-napájené RPi, externí VMOT | Uživatel naměřil VMOT 15 V, VDD/RESET/SLEEP 3,3 V, EN 0 V, STEP 0/3,3 V, VREF 0,389 V |
| US-17HS4023 obě vinutí | Uživatel naměřil 3,8 Ω na každém vinutí; po propojení konektoru s driverem motor reaguje |
| Plynulý průběh 1/16, 300→1600 a 300→3200 impulzů/s, ramp | Uživatel potvrdil výrazně lepší pohyb a funkční rychlejší variantu; přesný úhel, rychlost a teplota nezměřeny; doporučená VREF 0,48 V, finální měření nesděleno |
| Nový CLI motor_test.py | PASS: 5 offline testů (profil, symetrická rampa, rozsahy, počet impulzů a vypnutí EN při přerušení); CLI dry-run bez GPIO; celý lokální tests/run.sh PASS |
| Nový CLI na fyzickém RPi | ČEKÁ NA OVĚŘENÍ; dřívější inline Python se stejnou rampou fyzicky fungoval |
| MPU-6050 na RPi 3B+, finální mechanika a integrovaný S9 scan | ČEKÁ NA HW; zapojení a samostatný test v [RPI_BENCH.md](RPI_BENCH.md) |

XIAO firmware nezměněn, výchozí pohyb stále zakázaný. Produkční HUB bez změn.
