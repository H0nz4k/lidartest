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
