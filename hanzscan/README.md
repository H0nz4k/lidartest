# HanzScan 2.13.0 · 3D skener S9

**[Zrcadlit Y](docs/STUDIO.md#zrcadlit-y)** je v panelu pro nové skeny zapnuté. Ve Studiu si můžeš porovnat obě orientace před exportem nebo skládáním skenů.

**[Dřevník, strom a pozemek](docs/RPI_V2.md#dřevník-a-další-objekty)** mají vlastní profily pro točnu 360°. Pro detail polen začni zkouškou na 6 otáček s filtrem Outdoor 5 mm. Po přerušení skenu můžeš [stáhnout uložené body a diagnostiku](docs/RPI_V2.md#přerušený-sken).

**[Uložit rentgen HTML](docs/STUDIO.md#rentgen)** vytvoří samostatný interaktivní pohled na sken, výřez nebo vrstvy spojené přes ICP. Soubor otevřeš i bez připojení ke skeneru.

**[Spojovací sken](docs/STUDIO.md#automatické-složení-přes-icp)** doplní mezistanoviště mezi dvěma detailními skeny. Čtyři otáčky zaberou asi 40 sekund. Studio použije jeho body pro zarovnání a ve výchozím nastavení je vynechá ze společného PLY.

**[Točna a vodováha](docs/RPI_V2.md#točna-a-vodováha)** ukazuje při skenu 360° směr od startu podle STEP a porovnává náklon MPU-6050 během dvou posledních otáček.

**[Studio → 3D pohled](docs/STUDIO.md#3d-pohled-a-výřez)** přepíná mezi náhledem, plnými body, povrchem a body se sítí. V půdorysu můžeš vyříznout strom, prohlédnout si ho z různých stran a uložit výběr do PLY.

**[Studio → Složení](docs/STUDIO.md#automatické-složení-přes-icp)** zarovná 2 až 6 skenů včetně výškového rozdílu. Výsledek si zkontroluješ po vrstvách a stáhneš jako společné PLY.

**[Studio → Přehled](docs/STUDIO.md#přehled)** zobrazí všech šest pohledů z původního PLY. Kliknutím otevřeš detail, který lze přiblížit a uložit do PNG.

[Outdoor a obrácení osy Z](docs/STUDIO.md#outdoor-a-obrácení-osy-z) jsou k dispozici při skenování i ve Studiu. Outdoor potřebuje nejméně dva průjezdy nebo dvě otáčky.

**[Raspberry Pi a točna 360° – zapojení, start a kalibrace](docs/RPI_V2.md)**

Od verze 2.2 lze na Pi 3B+ zapnout [DMA pro GPIO23](docs/RPI_V2.md#dma-pro-gpio23) pomocí `--verified-360 --dma`. Na Trixie nejprve spusť `bash hanzscan/scripts/setup-dma.sh` s vypnutým VMOT. Výchozí zůstává C.

Plynulý sken jedním směrem, 1–100 otáček, High Density a volitelný magnetický index.
Profil `--verified-360` je určen pouze pro mechanicky ověřenou točnu bez kabelů přes osu.
Pro původní sestavu zůstává [režim tam a zpět do 180°](docs/RPI_V1.md).
[Studio](docs/STUDIO.md) otevře také starší skeny.

## XIAO ESP32-S3 + 360 S9

Samostatný experimentální skener: jedna svislá 360° rovina LiDARu,
motorem otočená kolem svislé osy v rozsahu max. 180°. XIAO vytváří
vlastní Wi-Fi, hostuje web a ukládá řez jen na dobu jeho přenosu.
Telefon/notebook skládá skutečná XYZ data a exportuje PLY. Raspberry Pi
není pro tento režim potřeba. Původní RPi radar/SLAM zůstávají beze změny.

## Raspberry Pi – telefon bez internetu

[3D Studio](docs/STUDIO.md) poskytuje přehled dokončených skenů, půdorys,
čtyři boční pohledy, hustotu, porovnání filtrů, měření vzdáleností a automatické složení až šesti
stanovišť. [Aktualizace a spuštění](docs/RPI_V1.md) zachovává historii z V1.2.


Nový [RPi V1](docs/RPI_V1.md) je samostatný režim pro RPi 3B+ + S9 + A4988.
Nabízí mobilní panel bez klíče pro důvěryhodnou LAN/AP, vlastní hotspot, dvouosou vodováhu MPU-6050,
RGB indikaci, test motoru, START/STOP, plynulé průjezdy tam/zpět s průběžným LiDARem, živé mračno a lokální CSV/PLY/JSON
s volitelnou GPS polohou. První běh je diagnostický, bez pohybu;
mechanika a měření na skutečném RPi čekají na ověření.

## Stav

- ETA Raggio LD00_L7: skutečný 47B UART rámec z listopadu 2026,
  115200 baud, CRC-8 poly 0x4D; nový C++ dekodér s touto testovací sadou.
- 360 S9: **výchozí model firmware**, UART 115200 8N1, 36B rámce
  s 8 měřeními. Kontrolní součet i C++ dekodér ověřeny na všech
  2602 úplných rámcích reálného odposlechu. ETA zůstává volitelný
  přes SCAN_LIDAR_MODEL 0. Viz [srovnání LiDARů](docs/LIDAR_COMPARISON.md).
- Napájení: návrh pro stávající BYD 4S2P, 14,4 V / 72 Wh (max. 16,8 V)
  pro VMOT a buck 5 V / 3 A pro ostatní elektroniku. Před bateriovým
  provozem a nabíjením ověřit BMS, konektor, zdroj, odběr a teplotu.
- **RPi 3B+ stolní test 24. 12. 2026:** US-17HS4023 + HW-134A (A4988), 3sekční DIP, fungující plynulý pohyb i rychlejší profil; [zapojení a motorový test](docs/RPI_BENCH.md). MPU-6050 na tomto Pi a integrovaný scan čekají na ověření.
- XIAO firmware je návrh prototypu, jeho motor je ve výchozí konfiguraci **zamčený**. Skutečné napětí UART, jmenovitý proud motoru, převod, orientaci hlavy a úhlovou přesnost je ještě nutné ověřit.
- MPU6050 je volitelná klidová diagnostika gravitace, ne absolutní
  snímač natočení kolem svislé osy. Úhel v1 určuje počet kroků;
  ztracené kroky nejsou detekovány. Později lze doplnit enkodér.
- V1 není mobilní SLAM; jeden stojan, jeden scan. Exporty lze
  registrovat ručně v CloudCompare. Kamera, barevné body a registrace skenů jsou budoucí etapa.
- Ovládací panel: NO START/STOP na D10, adresovatelná RGB LED na D6.
  A4988 pro US-17HS4023; ověřit proud skutečné varianty motoru.

## Dokumentace a soubory

- [Elektrické schéma, BOM, pinout](docs/HARDWARE.md)
- [RPi 3B+ V1: HW-134A, DIP, plynulý motorový test, MPU-6050](docs/RPI_BENCH.md)
- [Motorový test na RPi](tools/motor_test.py)
- [Bateriové napájení, ochrany a nabíjení](docs/POWER_4S.md)
- [Mechanika, geometrie a kalibrace](docs/MECHANICS.md)
- [Otočná mechanika z dostupných dílů (HDD / samostatná osa)](docs/MECHANICS_SALVAGE.md)
- [Bezpečný první start a ověření](docs/COMMISSIONING.md)
- [Výsledky testů a překladů](docs/VERIFICATION.md)
- [Terénní analýza S9: až 8,922 m v testovaných záznamech](docs/S9_FIELD_TEST.md)
- [Firmware](src/main.cpp), [konfigurace](include/config.h)
- [Parser S9 (36 B) a ETA (47 B)](include/scan_core.h)
- [Webový klient a demo](web/index.html), [XYZ + PLY](web/geometry.js)
- [Testy](tests/), [PlatformIO](platformio.ini)

## Překlad a nahrání

V pracovním klonu repozitáře:

```bash
cd hanzscan
python3 -m venv .venv
source .venv/bin/activate
pip install platformio
pio run
pio device list
pio run -t upload
pio device monitor
```

Při prvním flashování odpoj napájení motoru (VMOT). XIAO napájej
přes USB-C; S9 samostatným ověřeným 5V zdrojem a se společnou GND.
Před připojením TX k D7 ověř logickou úroveň. Přenosný režim ze
4S packu až podle [POWER_4S](docs/POWER_4S.md). Nabíjení není funkcí
firmware. Pro ETA vytvoř ignorované include/config_local.h
s `#define SCAN_LIDAR_MODEL 0`; výchozí S9 je 1. Oba modely 115200.

Připoj telefon k Wi-Fi **HanzScan-3D** (výchozí heslo pro izolovaný test
`HanzScan-Bench`), otevři **http://192.168.4.1/**. Vlastní heslo nastav
před používáním mimo bench v ignorovaném `include/config_local.h`.
Skenování je zpočátku zakázané; v diagnostice se pouze sledují rámce,
kontrolní součet a otáčky. Postup odemčení až po [ověření](docs/COMMISSIONING.md).
AP podporuje jedno připojené zařízení; nepřemosťovat do internetu.

Pro offline demonstraci otevři soubor `web/index.html` v prohlížeči,
klikni Demo. Demo generuje syntetickou místnost, nikoli naměřená data.

## Offline testy (bez LiDARu)

```bash
bash tests/run.sh
```

ESP32 build, flash, elektrické zkoušky a skutečné skenování jsou
samostatná ověření; úspěšný hostitelský test je nenahrazuje.

## Jak sken probíhá

1. Ruční mechanická nula + potvrzení (žádný automatický pohyb po zapnutí).
2. Start z webu nebo povolení fyzického START v otevřené stránce
   (stálá zelená, stisk tlačítka). Opakovaný stisk zastaví sken.
   Bez stránky se samostatně neukládají naměřená data. Výchozí nejvýše 180°, krok 2° (91 řezů při 180°), pouze
   konfigurací lze po ověření změnit rozsah. Osa se pohybuje jen mezi řezy.
3. Na každé poloze se ustálí 350 ms a odečte se jedna celá 360° otáčka
   mezi dvěma po sobě jdoucími přechody úhlu přes nulu. Rámce s chybným kontrolním součtem
   a neplatné vzdálenosti (S9 0x8000, ETA nula) nejsou exportovány. Ztracený rámec může vytvořit díru.
4. Řez se odešle prohlížeči; až po potvrzení identifikátoru scan/řez
   se provede další krok. Řez nepřekračuje 1024 nenulových bodů,
   přetečení je chyba, nikoli tiché oříznutí.
5. Dokončení či chyba vypne EN driveru; po odpojení prohlížeče
   další řez nevznikne bez potvrzení, nejpozději po 8 s čekání se
   vypne driver. Nový scan vyžaduje ruční nulu. Základnu neotáčet
   při držení motorem; odpojit VMOT před manipulací.
6. PLY obsahuje XYZ v metrech a raw kvalitu/intenzitu z vybraného LiDARu; stupnice nejsou kalibrované ani vzájemně srovnatelné; při chybě lze exportovat
   částečný scan, případný název souboru ho odlišuje.

HTTP je jen v izolované WPA2 síti, bez vzdáleného nasazení.
STOP v prohlížeči i tlačítkem je doplňkový, **nenahrazuje fyzický vypínač VMOT**.
