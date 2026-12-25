# HanzScan 2.13.0 · točna 360° s Raspberry Pi 3B+

[Outdoor a obrácení osy Z](STUDIO.md#outdoor-a-obrácení-osy-z) jsou k dispozici při skenování i ve Studiu. Outdoor potřebuje nejméně dva průjezdy nebo dvě otáčky.

S9 měří ve svislé rovině. A4988 otáčí celou sestavou kolem svislé osy.
Režim **Točna 360°** provede 1 až 100 celých otáček stejným směrem.
Počet je vždy konečný. Žádné automatické spuštění po zapnutí nebo obnovení spojení.

V2.3 ukládá dávky bodů v samostatném vlákně. Pomalý zápis na SD kartu tak neblokuje pravidelnou kontrolu motoru. Při zaplnění fronty 16 dávek se pohyb zastaví. Časový limit hlídání motoru zůstává jedna sekunda. Metadata uvádějí nejdelší dobu zápisu dávky na pozadí v milisekundách (`max_write_ms`) a největší počet rozpracovaných dávek (`write_queue_peak`). [Přehled ve Studiu](STUDIO.md#přehled) zobrazí i nedokončené skeny s uloženým PLY.

Od verze 2.5.3 se při pohybu nekontrolují soubory exportů při každém dotazu na stav. Při zpracování větší dávky dat z LiDARu server průběžně kontroluje motor. Hodnota `max_beat_gap_ms` v metadatech udává nejdelší interval mezi potvrzeními běhu, který řídicí proces zaznamenal při aktivním motoru. Při překročení limitu 1 000 ms hlásí watchdog DMA přímo dobu od posledního potvrzení. Volba **Pokračovat bez prohlížeče** řeší spojení telefonu se serverem. Na tento místní časový limit nemá vliv.

Ve verzi 2.6.2 převádí rámce na body samostatné vlákno. Řídicí smyčka kontroluje stav LiDARu, motoru, spojení, fronty a převodu dat. Potvrzení motoru dál vyprší po 1 000 ms. Zaseknutý převod zastaví sken také při prodlevě přes dvě sekundy nebo při nahromadění tří čtvrtin historie STEP. Při STOP se motor vypíná před čekáním na zpracování zbytku dat. Metadata uvádějí nejdelší dobu zpracování dávky (`max_conversion_ms`) a největší pozorovanou frontu rámců před převodem (`frame_queue_peak`).

## Točna a vodováha

Při skenu **Točna 360°** je nahoře startovní směr 0°. Značka jede doprava přes 90°, doleva přes 270°. Poloha vychází z impulzů STEP. Nejde o azimut, polohu vnitřního rotoru S9 ani kontrolu vynechaných kroků. Po zastavení zůstane poslední odhad. Další sken začíná od nuly.

Bublina ukazuje vyhlazený aktuální náklon. Graf používá čas každého platného vzorku akcelerometru a poslední předchozí STEP. Zobrazuje průměry po 5° pro příčný (tyrkysová) a podélný (žlutá) náklon. Plná čára patří zobrazené otáčce, čárkovaná předchozí. **Rozkmit** je rozdíl nejvyššího a nejnižšího průměru v dosud obsazených sektorech dané otáčky. Mezery označují chybějící údaje. Porovnávej otáčky při podobné rychlosti. Náklon osy, upevnění senzoru i zrychlení při pohybu mohou ovlivnit výsledek.

Pi zaznamenává profil i při povoleném běhu bez prohlížeče. Pokud má platná data, uloží v `metadata.json` položku `tilt_profile`. Pole `turns` obsahuje pro každou zahájenou otáčku 72 dvojic v pořadí příčný a podélný náklon ve stupních, od 0° po směru hodinových ručiček. Prázdný sektor má hodnotu `null`. Bez MPU funguje ukazatel polohy samostatně. Záznam neprovádí korekci souřadnic mračna.

## Mechanika a napájení

- Ověř celý obvod s vypnutým napájením. Na otočné části musí být i zdroje, elektronika a všechny kabely včetně USB. Při pevném hřídeli se tělo motoru může otáčet opačně, než čekáš.
- Zajisti akumulátory, vyvaž hmotu, zkontroluj házení a vůli. Ponech volný výhled laseru. Optický střed umísti co nejblíž ose točny. Vypínač VMOT musí být dosažitelný mimo dráhu otáčení.
- Pi napájej stabilním zdrojem 5 V přes jeho napájecí vstup. S9 má 5V napájení a USB–UART na `/dev/ttyUSB0`, 115200 baud. Modrý TX senzoru vede na RX převodníku. Ověř proudovou rezervu zdroje i převodníku při rozběhu, nespojuj dva výstupy 5 V.
- Pro A4988 ponech samostatnou motorovou větev s ověřeným napětím 15 V a společnou GND. U VMOT použij alespoň 100 µF / 35 V se správnou polaritou. Použij jištění u zdroje. Motor ani jeho vinutí nepřepojuj pod napětím. Žádných 15 V do Pi.
- Webový STOP vyžaduje spojení. Pro první test měj u sebe fyzické odpojení VMOT a zůstaň u přístroje. Server je bez hesla, používej jen důvěryhodnou LAN nebo vlastní hotspot.

## Zapojení

[Mapa pro ruční pájení HAT R01 – pohled shora i zespodu](HanzScan-HAT-R01.png)

Při pohledu na stranu pájení drž USB konektory dole. Pin 1 je vpravo nahoře na liště.
A4988 dej do patice a nech přístup k trimru. Polaritu ověř podle označení EN a VMOT.
GPIO27 (fyzický pin 13) je návrh rezervy pro spínací tlačítko proti GND. HanzScan 2.13.0 ho zatím nečte.
GPIO17 vyhraď pro volitelný Hallův senzor, nepoužívej na něm současně původní Wi-Fi LED.

| Funkce | BCM | Fyzický pin na Pi |
|---|---:|---:|
| A4988 EN, aktivní LOW, externí 6,8 kΩ na 3,3 V | 25 | 22 |
| STEP | 23 | 16 |
| DIR | 24 | 18 |
| VDD, RESET a SLEEP na 3,3 V | – | 1 |
| Společná zem, včetně záporného pólu VMOT | – | 6 |
| MPU-6050 SDA / SCL | 2 / 3 | 3 / 5 |
| RGB zelená / červená / modrá | 16 / 20 / 21 | 36 / 38 / 40 |
| Volitelný Hallův výstup, aktivní LOW | 17 | 11 |

Každá barva má vlastní odpor 330–470 Ω, společná katoda jde na GND.
MPU napájej z 3,3 V s I²C pull-upy na 3,3 V. Vodováhu nastav v klidu.
Dynamická korekce náklonu ani absolutní měření azimutu se neprovádí.
Jedno vinutí motoru US-17HS4023 připoj na 1A a 1B, druhé na 2A a 2B.
MS1, MS2 a MS3 na HIGH přes DIP. Při přímém pohonu 200 × 16 = 3200 STEP na jednu otáčku.
[Původní zapojení](RPI_V1.md) · [GPIO Raspberry Pi](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio)

## Aktualizace a start

Počkej na dokončení všech exportů. Pro běžící instalaci V1.3 stačí následující příkazy.
Pro čistou instalaci použij i [závislosti RPi](RPI_V1.md).

```bash
cd /opt/lidar/lidartest &&
git switch feature/hanzscan-xiao-3d &&
git pull --ff-only
```

**Jen po ověření volné točny bez kabelů přes osu** spusť server na pozadí.

```bash
bash hanzscan/scripts/start-rpi.sh --verified-360
```

Skript vypíše adresu webu. Motor se při spuštění nerozjede. Pro starou kabelovou sestavu použij pouze níže uvedený profil. Zachovává limit 180° pro průjezd. V2 vyžaduje samostatnou volbu na serveru i potvrzení v prohlížeči.

```bash
bash hanzscan/scripts/start-rpi.sh --verified-travel
```

## DMA pro GPIO23

Na Pi 3B+ je volitelně dostupné časování STEP přes DMA. Stejné zapojení, EN a DIR zůstávají na GPIO25 a GPIO24. Použij vyhrazený lokální [pigpiod](https://abyz.me.uk/rpi/pigpio/pigpiod.html) s povoleným vzorkováním. Ostatní programy nesmí současně používat generátor vln, hardwarové PWM ani zvuk přes PCM/PWM. Klient potřebuje [wave_create_and_pad](https://abyz.me.uk/rpi/pigpio/python.html#wave_create_and_pad), například z python3-pigpio 1.78. Na Raspberry Pi OS Trixie instaluj klienta a démona zvlášť. Debian [balí jen klienta](https://packages.debian.org/trixie/python3-pigpio). Samotná dostupnost klienta nezaručuje podporu DMA v jádře.

Po dokončení exportu a aktualizaci větve vypni VMOT. Na vyhrazeném Raspberry Pi 3B+ spusť jako běžný uživatel následující příkazy. První spuštění vyžaduje internet a sudo pro instalaci závislostí a spuštění démona. Stejné příkazy použij po restartu Pi.

```bash
cd /opt/lidar/lidartest &&
bash hanzscan/scripts/setup-dma.sh &&
bash hanzscan/scripts/start-rpi.sh --verified-360 --dma
```

Skript ověří SHA-256 zdrojového archivu [pigpio v79](https://github.com/joan2937/pigpio/tree/v79), sestaví pouze démona a uloží ho do `/usr/local/libexec/hanzscan/pigpiod`. Python klient pochází z `python3-pigpio`. HanzScan nejprve zkouší místní adresu `::1` a poté `127.0.0.1` na portu 8888. Démon přijímá místní spojení, má vypnuté FIFO a zápis omezený na GPIO23. Skript nezavádí automatické spouštění po startu systému. Cizí instanci démona nevypne. Při chybě připojení ověř `uname -r` a `pgrep -a pigpiod`. Sestavení bez instalace a přístupu k pinům lze ověřit příkazem `bash hanzscan/scripts/setup-dma.sh --build-only`.

Ověř **STEP DMA** a **EN HIGH / STEP LOW**. Zapni VMOT až při zajištěné volné dráze. Pro první zkoušku spusť 90° při 100 STEP/s a během pohybu stiskni STOP. Zkontroluj skutečné zastavení, uvolnění motoru a stav GPIO. Při pochybnostech odpoj VMOT. Po zastavení nastav novou výchozí polohu. Pro srovnání s C zkus jednu otáčku vpravo, HD vypnuto, minimum 100 a maximum 350 STEP/s, rampa 800. Při 3200 STEP na otáčku trvá přibližně 12,60 s.

- DMA vysílá dva navazující konečné bloky, každý typicky kolem 120 ms. Při nízké rychlosti může trvat až jednu periodu navíc. Vysoká úroveň trvá 50 µs. Žádné nekonečné opakování. Během přípravy dalšího bloku LiDAR dál měří.
- Zpětný odečet hran GPIO23 určuje čas a počet STEP. Zpracování rámců čeká na potvrzenou časovou osu, motor na LiDAR nečeká. U přerušeného pohybu může několik posledních hlášení chybět. Mechanická poloha zůstává odhadem.
- STOP a ukončení serveru deaktivují EN, přeruší vysílání a nastaví STEP LOW. Rodič po ukončení procesu znovu nastaví a zkontroluje oba piny. Při výpadku démona nelze zaručit okamžité ukončení DMA. Při nepotvrzeném ukončení odpoj VMOT, ověř démona a restartuj server. Fyzický vypínač zůstává nutný.
- Skript před výměnou serveru ověřuje připojení k démonu. K původnímu řízení v C se po dokončení práce vrať příkazem `bash hanzscan/scripts/start-rpi.sh --verified-360`. Parametry jako `--reverse` zadej znovu.

## Nastavení na notebooku a telefonu

**Zrcadlit Y** mění znaménko souřadnice Y v náhledu, v barevném a filtrovaném PLY. Volba je při otevření panelu pro nový sken zapnutá. Směr motoru i data v `scan.ply` a `points.csv` zůstávají stejné. Pro ověření stran porovnej ve [Studiu](STUDIO.md#zrcadlit-y) půdorys se skutečnou polohou tří různých objektů.

V režimu **Točna 360°** vyber jeden z dvanácti profilů. Výběr nastaví počet otáček a rychlost. Profily Outdoor podle vzdálenosti a Maximum nastaví i filtr. Všechny profily zachovají směr, korekce, zarovnání, obarvení a volbu pokračovat bez prohlížeče. Pohyb potvrdíš až při START SCAN. Časy odpovídají 3200 STEP na otáčku bez následného zpracování.

| Profil | Otáčky | Rychlost v STEP/s | Čas pohybu |
|---|---:|---|---:|
| Dřevo · zkouška | 6 | HD 50, Outdoor 5 mm | 6:35 |
| Dřevo · detail | 24 | HD 50, Outdoor 5 mm | 25:41 |
| Strom | 18 | HD 75, Outdoor 10 mm | 12:53 |
| Pozemek | 12 | HD 100, Outdoor 10 mm | 6:28 |
| Test (výchozí) | 1 | 100 → 350, rampa 800 | 0:13 |
| Rychlý | 3 | 100 → 350, rampa 800 | 0:31 |
| Spojovací | 4 | 100 → 350, rampa 800 | 0:40 |
| Dílna | 6 | HD 100, střídá 94–106 | 3:17 |
| Detail | 12 | HD 50, střídá 47–53 | 12:57 |
| Zlatý střed | 20 | HD 100, střídá 94–106 | 10:42 |
| Maximum Indoor | 50 | HD 50, střídá 47–53 | 53:13 |
| Maximum Outdoor | 50 | HD 50, střídá 47–53 | 53:13 |

**Spojovací** označí záznam jako pomocný (`registration_only`). Pořiď ho mezi hlavními stanovišti s výhledem na společné pevné objekty. Profil zachová volbu filtru a vypne HD. Ručně zadané čtyři otáčky samy o sobě záznam jako pomocný neoznačí. Změna počtu otáček, rychlosti nebo rampy označení zruší. Při skládání můžeš roli skenu změnit ve Studiu.

**Zlatý střed** nastaví 20 otáček, základ HD 100 STEP/s a rampu 800 mikrokroků. Zachová vybraný filtr. Počet naměřených bodů závisí na době měření a platných odrazech. Rovnoměrnost pokrytí lze ověřit srovnáním obou profilů ze stejného místa.

**Maximum Indoor** zvolí filtr 3 mm. Ten průměruje body v buňkách s alespoň dvěma měřeními. **Maximum Outdoor** porovná liché a sudé otáčky a shody průměruje v buňkách 10 mm. Obě varianty ukládají původní `scan.ply`. Při změně filtru nebo počtu otáček se zvýraznění profilu upraví podle aktuálních hodnot. Pro téměř hodinový sken předem zkontroluj napájení a prostor na kartě. Volba **Pokračovat i bez prohlížeče** je při otevření panelu zapnutá. Přepnutí profilu ani režimu pohybu ji nezmění.

Test je při filtru Outdoor nedostupný, protože vyžaduje alespoň dvě otáčky. V běžném režimu proběhne rozjezd na prvních 800 impulsech a brzdění na posledních 800 impulsech celé série. V režimu **High Density (HD)** se rychlost mění mezi otáčkami bez zastavení. HD má vlastní základ a přebírá pole **Rampa**. Předvolby nastaví 800 mikrokroků. Při 3200 STEP na otáčku se rychlost plynule mění od 400 mikrokroků před hranicí otáčky do 400 po ní. Rozjezd a dojezd probíhají jen na krajích celé série. Na začátku a konci je rychlost poloviční oproti cíli příslušné otáčky, nejvýše 100 a nejméně 1 STEP/s. Při základu HD 50 se tedy rozjíždíš z 25 STEP/s. Délka přechodu je omezena na 2 až polovinu počtu mikrokroků na otáčku, aby se rampy nepřekrývaly. STOP přeruší pohyb bez čekání na dojezd.

DMA i C používají stejnou křivku s plynulým začátkem i koncem (smoothstep). V metadatech je tvar v `hd_curve`, cíle v `pass_speeds` a použitá délka rampy ve třetí položce `motor_profile`. Změny rychlosti mohou pomoci vyplnit mezery mezi stopami LiDARu. Záleží na scéně a stabilitě mechaniky.

Hodnoty můžeš upravit i po výběru profilu. Tlačítko **100 → 350 · rampa 800 · vypnout HD** obnoví běžný profil bez změny počtu otáček. Při pohybu je nastavení uzamčené.

Klepni na − nebo +, napiš číslo přímo nebo v poli použij ↑ a ↓. Shift s kliknutím nebo šipkou zvětší krok desetkrát. Rychlost měníš po 10 STEP/s, základ HD po 5 STEP/s, rampu po 50 krocích, počet otáček po jedné a korekci LiDARu po 0,1°.

### Dřevník a další objekty

Začni profilem **Dřevo · zkouška** asi 0,8–1 m před čely polen, přibližně v polovině výšky hranice. **Dosah náhledu** přepni na 2 m. Změní se pouze zobrazení, v originálu zůstane i okolí. Zkontroluj ve Studiu **Plné body → Půdorys → Výřez**. Pokud jsou vidět spáry mezi poleny, zkus **Dřevo · detail**. Když je část dřeva schovaná, posuň skener o 30–50 cm stranou. Nech v obou záběrech sloupek dřevníku a další pevné hrany pro ICP.

Pro dřevo počítej s odstupem 0,5–1,5 m. Outdoor 5 mm porovná liché a sudé otáčky a potvrzené body zprůměruje v menších buňkách. Při stejné scéně tak může zachovat víc bodů než Outdoor 10 mm. Velikost buňky neurčuje přesnost měření. Množství detailů ověř na původním PLY. **Strom** počítá s odstupem 1,5–3 m a **Pozemek** s 3–6 m. Vzdálenosti slouží k volbě stanoviště. Všechny čtyři profily využívají rampu 800 a souvislou rotaci 360°.

### Nápověda k filtrům

V nabídce **Filtr mračna** najeď myší na hodnotu. Na telefonu se doporučení zobrazí také pod vybraným filtrem. V prohlížečích se systémovou nabídkou se nápověda může zobrazit až po výběru. Při změně profilu se popis přizpůsobí novému filtru.

## První otáčka

1. Udělej dvě značky proti sobě na otočné a pevné části. Zkus **90° vpravo** při pohledu shora. U přímého pohonu očekávej 800 STEP. Opačný směr oprav spuštěním se stejnými parametry a přidaným `--reverse`. Vrať se o 90° vlevo.
2. V panelu zvol **Točna 360°**, profil **Test · 1×**. Pro první zkoušku můžeš **Pokračovat i bez prohlížeče** ručně vypnout. Ověř LiDAR a potvrď START SCAN. Přibližně 13 sekund pohybu, potom export. Srovnej značky a zkontroluj EN HIGH / STEP LOW.
3. Po ověření zkus 3–4 otáčky a filtr 5 mm. V HD se průběžně vystřídají rychlosti 50, 53, 47, 51, 49 a 52 STEP/s při základu 50. Bez HD se použijí nastavené rychlosti a jedna společná rampa na začátku a na konci. Při stejném minimu a maximu je rychlost konstantní.
4. Při výchozím nastavení **Pokračovat i bez prohlížeče** běží sken na Pi i po zamknutí telefonu. Bez této volby se pohyb po ztrátě spojení původní stránky zhruba po 5 s zastaví. STOP funguje i z nově otevřené stránky. Po odpojení Wi-Fi vzdálený STOP k dispozici není.

### Přizpůsobení konstrukci

Volby patří za parametr profilu. Při každém spuštění znovu zadej všechny potřebné volby.

| Volba | Význam |
|---|---|
| `--steps-per-rev 6400` | Příklad redukce 2:1, dvě otáčky motoru na jednu otáčku plošiny. Výchozí hodnota 3200. |
| `--reverse` | Obrátí polaritu DIR pro sken i testy. |
| `--pivot 0.025 0 0` | Příklad posunu středu S9 o 25 mm v kladném radiálním směru. Pořadí v metrech je radiálně v rovině skenu, tečně, svisle nahoru. Výchozí hodnoty jsou nuly. |
| `--hall-index` | Volitelná kontrola jednou za otáčku na GPIO17. |

Po změně montáže ověř korekci S9 podle podlahy a stěn. Výchozích +103° odpovídá původnímu odhadu pro dílnu. Změnu zadej před skenem v panelu.

### Volitelný magnet

Jeden magnet upevni na základnu, senzor na točnu. Příklad je [TI DRV5033](https://www.ti.com/lit/ds/symlink/drv5033.pdf) s výstupem open-drain. Napájej jej z 3,3 V, přidej 100 nF mezi napájení a GND přímo u senzoru, OUT připoj na GPIO17 a přes 6,8–10 kΩ na 3,3 V. Dodrž pinout konkrétního pouzdra. Na GPIO nesmí přijít 5 V. Při použití GPIO17 vypni případný starší indikátor Wi-Fi na stejném pinu.

Panel ukazuje průchody a odchylku rozestupu v STEP. První značka je jen reference, pro kontrolu rozestupu potřebuješ dvě. Varování se zobrazí při chybějící značce nebo rozdílu větším než 1 % a současně více než 3 STEP. Zpoždění Linuxu může posunout odečet. Jde pouze o diagnostiku, bez automatického zastavení nebo úpravy souřadnic.

## Přerušený sken

Pokud hlídání DMA nedostane včas potvrzení z řídicího procesu na Pi, vypne pohon. Zkontroluj stav EN HIGH / STEP LOW. Při chybě ověření odpoj VMOT. Po uložení částečného skenu jsou nahoře **Originál PLY** a **JSON**. Před novým skenem si oba stáhni. Při chybě zápisu nemusí být PLY dostupné. Zkontroluj také adresář `~/hanzscan-data/` na Pi. Nedokončený sken se automaticky nebarví ani nefiltruje.

V JSON ukazuje `pass_counts` počty bodů včetně nedokončené otáčky. Od verze 2.12.0 zaznamenává `control_peaks_ms` nejdelší dobu kontroly podmínek pohybu (`guard`) a čekání na odpověď motorového procesu (`poll`) v milisekundách. Prodleva zahrnuje i čekání na přidělení CPU. Během poslední prodlevy může watchdog zastavit motor ještě před dalším měřením `max_beat_gap_ms`. Limit 1 000 ms platí i při zapnutém pokračování bez prohlížeče.

## Výsledky

Pod `~/hanzscan-data` vzniká složka každého skenu. V `points.csv` je úhel neomezený, například −720° na konci dvou pravých otáček. Vzorky před prvním STEP se přeskočí a spočítají v `pre_motion_points`. Číslo otáčky je v `pass_id`. Čas měření je odhad z UART, úhel vychází z historie vydaných STEP. Skutečná poloha bez enkodéru zůstává neznámá. V `metadata.json` sleduj `one_way`, `passes`, `steps_emitted`, `step_timing`, `unmatched_points` a při zapnuté kontrole `hall`.

Před startem točny server odhaduje potřebu 1 MB na sekundu plus 128 MiB rezervy. Na pomalé nebo zaplněné kartě může zápis přesto selhat. [Studio](STUDIO.md) otevře až 8 milionů bodů na jeden vstup, pro delší skeny používej filtrované PLY. Uchovej i původní PLY a metadata.

## Ověření bez hardwaru

```bash
cd hanzscan
OPENBLAS_NUM_THREADS=1 bash tests/run.sh
```

Volitelně s Python Playwright a Chromium spusť test mobilního panelu bez přístupu ke GPIO.

```bash
tmp=$(mktemp -d)
gcc -std=c11 -O2 -Wall -Wextra -Werror -shared -fPIC -DHS_TEST tools/step_native.c -o "$tmp/fake.so" &&
HS_FAKE_SO="$tmp/fake.so" python3 tests/turntable_browser.py
```
