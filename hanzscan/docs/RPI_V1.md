# HanzScan V1 — Raspberry Pi 3B+ + S9

[Outdoor a obrácení osy Z](STUDIO.md#outdoor-a-obrácení-osy-z) jsou k dispozici při skenování i ve Studiu. Outdoor potřebuje nejméně dva průjezdy nebo dvě otáčky.

Samostatný webový ovladač bez XIAO a bez internetu. Nezasahuje do
starého RPi radaru ani firmware XIAO. Před nasazením ověř hardware.

Pro novou [volnou točnu 360°](RPI_V2.md) použij samostatný profil.

## Aktualizace a start V2.1 pro stávající sestavu

Dokonči sken a počkej na export. Tento profil je pro RPi 3B+, S9 přes USB,
A4988 s přímým převodem 1/16, pevné MPU, RGB a ověřený rozsah 180°.
Spouštěj jako uživatel `bird` na důvěryhodné lokální síti.
Server nemá heslo. Nepřesměrovávej jeho port do internetu.

```bash
cd /opt/lidar/lidartest &&
git switch feature/hanzscan-xiao-3d &&
git pull --ff-only &&
sudo apt-get install -y build-essential linux-libc-dev python3-numpy python3-scipy &&
bash hanzscan/scripts/start-rpi.sh --verified-travel
```

Stávající instalace už má python3-serial, python3-gpiozero, python3-smbus a
pinctrl. Pokud seznam balíčků zastaral, spusť před instalací `sudo apt-get update`.
Skript sestaví knihovnu do soukromé cache uživatele. U předchozího serveru
spuštěného přes nohup kontroluje PID, adresář, příkaz i stav před jeho
ukončením. Běžící sken ani ukládání nepřeruší. Jinou instanci, například
systemd, je třeba spravovat přes její vlastní službu. Nový server se
spustí na pozadí s korekcí +103° a bez automatického pohybu.
Log je v `~/hanzscan.log`, PID v `~/hanzscan.pid`. Po aktualizaci obnov stránku.
Ověř označení V2.1 a v sekci Rychlost a rampa zkontroluj STEP C.

### 3D Studio

Po dokončení skenu jsou na hlavní stránce projekce a odkaz na `/studio`.
[Průvodce Studiem](STUDIO.md) popisuje historii, čtyři filtry, mapu hustoty,
řezy, měření, překrytí a export dvou skenů. Původní příkaz se
`start-rpi-v12.sh` funguje i po aktualizaci.

### Impulsy a čas měření

Knihovna v C generuje STEP na GPIO23 přes GPIO character device v2 na
`/dev/gpiochip0` s řadičem BCM2835/BCM2711. Používá absolutní termíny
CLOCK_MONOTONIC, záznam v mikrosekundách a kontrolu STOP a časového limitu
komunikace. EN a DIR zůstávají na GPIO25 a GPIO24. Přesnost ovlivňuje
plánovač Linuxu. Hodnoty v metadatech vyjadřují odeslané impulsy,
skutečný úhel motoru vyžaduje enkodér. Při chybě získání pinu
se pohyb nespustí. Pro stroje s `--limits` použij dosavadní Python
bez `--native-step`. Nový skript je určen pro tuto konkrétní sestavu
bez koncových spínačů. Ověř prostor pro kabely a dostupnost vypínače.

S9 se čte průběžně. Odhad času využívá pořadí vzorků, úhel, rychlost hlavy
a přenos UART. Čas následujícího vzorku se při zpoždění USB nemůže vrátit
před předchozí. CSV obsahuje také číslo průjezdu od 1, odhad monotónního
času v mikrosekundách a pořadí STEP. `frame_clock_clamps` počítá rámce
s časem posunutým dopředu kvůli překryvu. Tím se neodstraňuje neznámá
konstantní latence senzoru.

### Vodováha a prohlížeč

Polož základnu na rovinu ověřenou klasickou vodováhou. V klidu stiskni
**Nastavit nulu**. Použije se 16 posledních vzorků a reference se uloží
do `~/hanzscan-data/imu-zero.json`. Při pohybu nebo nedostupném MPU se
kalibrace odmítne. **Zrušit nulu** obnoví původní hodnoty.
Kalibrace je relativní a nemění geometrii skenu. Po přemontování ji zopakuj.

Prohlížeč pracuje lokálně v JavaScriptu a Canvas 2D. Vykresluje ortografickou
projekci s hloubkovou pamětí a měřítkem. Volby shora, čelně, z boku a 3D
obnovují záběr. Posun funguje i přes Shift a tažení. Kolečko nebo dvěma
prsty měníš zvětšení. Dosah omezuje jen náhled. Náhled obsahuje nejvýše
6000 živých bodů, po zpracování až 150 000. **Otevřít PLY** čte místní ASCII
PLY HanzScan s prvními sloupci XYZ po částech, zobrazuje až 200 000 bodů
a nikam soubor neposílá. **Zpět ke skeneru** vrátí živý náhled.

### Zpracování průjezdů

Původní `scan.ply` a CSV jsou zachované. Automatické zarovnání odhaduje pro
každý průjezd vůči prvnímu drobnou rotaci kolem svislé osy na vzorku bodů.
SciPy cKDTree hledá nejbližší sousedy do 60 mm. Změnu menší než 1° přijme
jen při zlepšení na výpočetní i kontrolní sadě. Při nedostatku dat se
korekce nepoužije. Výsledky obsahuje pole `alignment` v JSON. Tento postup
neřeší vyosení optiky ani skládání různých stanovišť. Barevné PLY a filtr
použijí přijaté korekce. Při chybě výpočtu zůstane dostupný původní export.
U velkých skenů počítej s časem na zpracování a místem navíc na kartě.

## Zapojení (BCM / fyzické piny)

| Funkce | BCM | Pin |
|---|---:|---:|
| LiDAR TX → RPi RX | 15 | 10 |
| RPi TX (rezerva, nezapojovat) | 14 | 8 |
| A4988 STEP | 23 | 16 |
| A4988 DIR | 24 | 18 |
| A4988 ENABLE (LOW = aktivní) | 25 | 22 |
| RGB R | 20 | 38 |
| RGB G | 16 | 36 |
| RGB B | 21 | 40 |
| MPU-6050 SDA | 2 | 3 |
| MPU-6050 SCL | 3 | 5 |
| Volitelný NC konec 1 | 5 | 29 |
| Volitelný NC konec 2 | 6 | 31 |
| 3,3 V | — | 1 |
| GND | — | 6, 9, 14 |

Barvy GPIO16 (zelená), GPIO20 (červená), GPIO21 (modrá) potvrzeny praktickým testem.
RGB: běžná čtyřvývodová LED se společnou **katodou na GND**.
Každý barevný vývod přes **vlastní 330–470 Ω rezistor** na příslušný GPIO.
Při společné anodě připoj společný vývod na 3,3 V (nikdy 5 V) a přidej
`--common-anode`. Pořadí nožiček zjisti podle konkrétní LED; nejde o
WS2812/NeoPixel. Před spuštěním vypni případný starý Wi-Fi blink skript
pokud používá některý z nových RGB pinů. SPI1 musí zůstat vypnuté.
Společná katoda může jít na sousední GND (fyzický pin 39).
Žádné jiné služby nepřepisujeme.

| RGB | Stav |
|---|---|
| Žlutá pomalu bliká | Čeká na připojený prohlížeč |
| Žlutá svítí | Telefon připojen, LiDAR bez platných dat |
| Zelená | Telefon i LiDAR v pořádku |
| Modrá rychle bliká | Pohyb / sken |
| Tyrkysová | Dokončeno |
| Červená bliká | STOP, chyba nebo ztráta spojení |

MPU-6050 připevni naplocho na **pevnou základnu**, součástkami nahoru.
VDD modulu 3,3 V (ověř variantu modulu), GND společná. SDA/SCL nesmí
být vytaženy na 5 V. Zapni I2C. Vodováha zobrazí podélný a příčný
náklon (akcelerometr, filtrovaná gravitace) a zelenou v toleranci ±1°.
Tato hranice je zvolená pro první test, nikoli garantovaná přesnost.
Porovnej s běžnou vodováhou; náklon desky vůči ose je nutné mechanicky
vyrovnat. Měř v klidu; MPU6050 nedává absolutní geografický azimut
a nekoriguje zatím bodové mračno. Zelená RGB znamená stav spojení,
nikoli vyrovnání stativu.

A4988 podle [RPI_BENCH](RPI_BENCH.md): VDD/RESET/SLEEP 3,3 V, MS1–3
na HIGH pro 1/16, VMOT ze samostatného ověřeného zdroje, GND společná,
100 µF/35 V přímo u VMOT. **10 kΩ pull-up EN na 3,3 V** drží driver
vypnutý při bootu / ukončení procesu. Fyzický odpojovač VMOT nutný,
softwarový STOP není nouzový vypínač. STOP ihned deaktivuje EN (HIGH),
nikoli až po ukončení záznamu. Po řízeném ukončení serveru se GPIO uvolní
a navíc se best-effort nastaví EN=HIGH a STEP=LOW pomocí `pinctrl`.
Tato softwarová ochrana nenahrazuje 10 kΩ pull-up ani odpojovač VMOT. Nepřipojuj motor pod napětím.
S9 přímo na GPIO UART: TX LiDARu (identifikovaný modrý vodič)
na RX Raspberry Pi, GPIO15 / fyzický pin 10, pouze po ověření
3,3V UART logiky. GPIO14 / pin 8 ponech nezapojený (pasivní příjem).
GND LiDARu a RPi spoj (např. fyzický pin 9); S9 napájej stabilními
5 V s odpovídající proudovou rezervou. Z napájecího napětí neplyne
úroveň UART. GPIO RPi nejsou tolerantní k 5 V; při 5V TX je nutný
převod úrovně na 3,3 V (ověřit signál před připojením).
Původní CP2102 zůstává volitelný přes `--serial /dev/ttyUSB0`. RPi samostatný regulovaný 5 V zdroj.
Baterie až po ověření ochrany a nabíječky dle [POWER_4S](POWER_4S.md).
NC spínače (jen s `--limits`) do GND, každý GPIO s 10 kΩ pull-up na
3,3 V. Otevření kteréhokoli ukončí pohyb. Umísti mimo plánovaný rozsah,
před mechanickými dorazy, s rezervou pro bezpečné zastavení.

## Instalace na testovacím RPi

```bash
cd /opt/lidar/lidartest
git fetch origin
git switch feature/hanzscan-xiao-3d
git pull --ff-only
sudo apt install -y python3-serial python3-gpiozero python3-lgpio python3-smbus i2c-tools
sudo raspi-config nonint do_i2c 0
# Jednorázově: Interface Options > Serial Port
# Login shell over serial? No. Serial port hardware? Yes.
sudo raspi-config
# Pokud byl UART právě povolen, restartuj Pi před spuštěním níže.
ls -l /dev/serial0
i2cdetect -y 1
# První start pouze diagnostika, bez ovládání driveru:
python3 hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --imu --rgb
```

Výchozí je `/dev/serial0`, 115200 baud, 8N1. Na RPi 3B+ je nutné
povolit hardwarový UART a vypnout přihlašovací konzoli na něm;
`enable_uart=1` stabilizuje také takt mini UART. Pokud zaznamenáš mnoho
chyb rámců, ověř signál, kabely a konfiguraci UARTu. Nepřepínej Bluetooth
bez dalšího ověření. Před připojením S9 lze pasivní RX ověřit původním
nástrojem:

```bash
python3 tools/sniff_uart.py --port /dev/serial0 --baud 115200 --seconds 10 --output captures/s9-gpio.bin
```

Otevři `http://IP_RPI:8768/` z telefonu na soukromé domácí síti.
Web se připojí automaticky, bez klíče. Pokud je připravená mechanika a ověřené zapojení,
ukonči diagnostiku Ctrl+C a spusť:

```bash
python3 hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --imu --rgb --allow-motion --max-angle 10
```

## Jednoduché testování motoru

Pro první test s USB CP2102 spusť místo běžného režimu:

```bash
python3 hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --serial /dev/ttyUSB0 --imu --rgb --allow-motion --bench-test --max-angle 10
```

- Tlačítka ← 90°, 90° → a 90° ↔ jsou samostatné relativní testy,
  bez LiDARu, MPU, GPS a předchozího potvrzování nuly. Každý pohyb vyžaduje
  potvrzení, že je motor odpojen od mechaniky nebo je skutečně ověřená
  volná dráha 90° v daném směru včetně kabelů a dorazů. Opakované
  relativní pohyby nesčítat bez kontroly mechaniky. Vpravo znamená
  DIR HIGH a záporný úhel, vlevo DIR LOW a kladný úhel při pohledu shora.
  Platí pro testy i oba režimy skenu. Pro opačnou kabeláž použij
  `--reverse`, který obrátí pouze úroveň DIR. Nastavenou polaritu ukazuje
  web v části Rychlost a rampa a ukládá ji do metadat jako `right_dir_high`.
- Při přímém převodu 1:1 a DIP 1/16 odpovídá 3200 impulsů jedné otáčce.
  Výchozí profil je 100 až 350 STEP/s a rampa 800 impulsů. Při shodných
  rychlostech se rampa neprojeví. 90° znamená 800 impulsů (s výchozí rampou asi 5,20 s).
  Webová sekce **Rychlost a rampa** platí pro následující test i sken.
  Obnovení stránky načte hodnoty serveru `--motor-min-speed`,
  `--motor-max-speed` a `--motor-ramp`. Při různé minimální a maximální
  rychlosti se motor rozjíždí a brzdí na konci každého průjezdu.
  Profil 300 až 3200 s rampou 800 je určený k pokusům s motorem.
  Při vysoké rychlosti vznikne méně otáček LiDARu na průjezd.
  Počítadlo měří odeslané
  STEP impulsy, ne skutečné natočení. GPIO motoru obsluhuje samostatný
  proces na dobu jednotlivého testu nebo skenu: UART, I2C, HTTP a zápis
  dat nesdílí GIL ani zámek řídicího vlákna s motorovým procesem. Minimální watchdog procesu drží
  ENABLE vypnutý při ztrátě komunikace s hlavním serverem (cca 1 s).
  Linux stále není garantovaný realtime systém; plynulost ověř na RPi.
- STOP ukončí motorový proces a hlavní server následně provede
  `pinctrl set 25 op dh` a `pinctrl set 23 op dl`, stejně jako ruční test.
  Přečte `pinctrl get 25` a `pinctrl get 23`; stav zobrazí ve webu.
  Stejný postup po dokončení, chybě a vypnutí serveru. Mezi řezy je EN
  aktivní kvůli držení pozice. Rezistor 10 kΩ na EN a odpojovač VMOT
  jsou nutné; softwarový odečet GPIO není měření napětí.
- Pro sken nastav mechanickou nulu při odpojeném VMOT, zkontroluj
  dráhu a znovu zapni VMOT. Zadej rozsah a klikni START SCAN; v jediném
  potvrzovacím dialogu potvrď nulu a volnou dráhu. Vodováha je volitelná.
  Při sudém počtu průjezdů sken končí na výchozí pozici, při lichém na konci. Nový sken vyžaduje potvrzenou výchozí polohu.

První rozsah skenu je 10°; `--bench-test` ho nezvětšuje.
Po ověření skutečného převodu, směru, kabelů a NC spínačů lze zvyšovat
rozsah s `--limits --max-angle 180`. Pro mechanicky ověřený volný rozsah
bez NC spínačů je explicitní alternativou `--verified-travel --max-angle 180`.
Použij pouze po ručním ověření celé dráhy 0–180° včetně rezervy,
kabelů a fyzického odpojovače VMOT; nikdy při neznámé poloze.
Software bez spínačů neměří skutečnou polohu ani nedetekuje doraz.
Výchozích 3200 kroků/otáčku je nominální hodnota, ne měřená poloha.
Přímá osa LiDARu je v modelu považována za přesně souosou s pivotem;
před metrickým použitím změř offset (`--pivot RADIAL TANGENTIAL VERTICAL` v metrech) a úhlovou nulu/směr
(`--theta-zero`, `--theta-sign`, `--reverse`, `--steps-per-rev`).
Ztracené kroky nejsou detekovány.

## Vlastní hotspot mimo dosah domácí Wi-Fi

Nejdřív nainstaluj aplikaci a nastav službu níže. Přepnutí Wi-Fi zruší SSH
přes právě používané wlan0; dělej z lokální konzole nebo přes Ethernet.
Předpokládá se funkční NetworkManager a wlan0.

```bash
sudo nmcli connection add type wifi ifname wlan0 con-name HanzScan-AP ssid HanzScan-V1
read -rsp 'Heslo hotspotu (min. 8 znaků): ' AP_PASSWORD; echo
sudo nmcli connection modify HanzScan-AP 802-11-wireless.mode ap \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$AP_PASSWORD" \
  ipv4.method shared ipv4.addresses 10.42.0.1/24 ipv6.method disabled \
  connection.autoconnect no
unset AP_PASSWORD
sudo nmcli connection up HanzScan-AP
```

Telefon připoj k HanzScan-V1 a otevři **http://10.42.0.1:8768/**.
Potvrď, že chceš zůstat na Wi-Fi bez internetu. Až po ověření nastav
autoconnect před odchodem do terénu:

```bash
sudo nmcli connection modify HanzScan-AP connection.autoconnect yes connection.autoconnect-priority 100
```

Zpět na domácí síť z lokální konzole: `sudo nmcli con down HanzScan-AP`,
`sudo nmcli con modify HanzScan-AP connection.autoconnect no` a aktivuj
dříve uložený domácí profil. Aplikaci nevystavuj do veřejného internetu.
Ovladač nemá přihlašovací klíč: každý klient v této síti může ovládat
motor. Používej výhradně vlastní důvěryhodnou LAN či chráněný WPA2
hotspot, bez veřejného přístupu či přesměrování portů.
Prohlížeč přes běžné HTTP nepovolí GPS: zadej souřadnice z telefonu
ručně. Automatická GPS vyžaduje důvěryhodné lokální HTTPS a souhlas
uživatele; aplikace je na tento režim připravena, certifikát zatím neřeší.

### Volitelná služba pro start bez notebooku

Nejprve vyzkoušej ruční start; ukonči ruční proces. Následující příkaz
pouze pro testovací RPi s uživatelem `bird` a uvedenou cestou.
Výchozí je diagnostika bez motoru. Po ověření přidej do ExecStart
`--allow-motion --max-angle 10`, následně daemon-reload a restart.
Nikdy se při startu služby automaticky nepohne motor.

```bash
sudo tee /etc/systemd/system/hanzscan-v1.service >/dev/null <<'EOF'
[Unit]
Description=HanzScan V1 local controller
After=network.target

[Service]
Type=simple
User=bird
WorkingDirectory=/opt/lidar/lidartest
ExecStart=/usr/bin/python3 /opt/lidar/lidartest/hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --imu --rgb
Restart=on-failure
UMask=0077

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now hanzscan-v1.service
systemctl status hanzscan-v1.service --no-pager
```

## Plynulý 3D sken a data

Výchozí webový režim nepoužívá kroky po úhlech ani čekání na celé otáčky
LiDARu. Nastav rozsah (např. 180°), 1 až 100 průjezdů a počáteční směr.
Do pole Průjezdy můžeš zadat libovolné celé číslo v tomto rozsahu.
Dva průjezdy jsou jeden cyklus tam a zpět. Po 12 průjezdech (6 cyklech)
se hlava vrátí na start. Lichý počet ji nechá na protější straně.
U dlouhých skenů počítej s místem pro CSV i PLY. Server odesílá hotové
soubory po 64 KiB, aby nemusel držet celý export v paměti.
Při 100 impulsech/s a 3200 impulsech/otáčku trvá jeden 180° průjezd
nominálně 16 sekund. Před prvním impulsem je prodleva 100 ms,
po změně DIR mezi průjezdy 1 ms. Hlavní proces předá všechny průjezdy
motoru najednou. Termíny STEP se plánují monotónními hodinami.
Při větším zpoždění se časování posune, aby motor nedoháněl zpoždění
sérií rychlých impulsů. Web i metadata `step_timing` ukazují rozestupy
mezi softwarovými příkazy STEP v rámci průjezdů, bez obratů.
Skutečný průběh na pinu ani úhel rotoru software neměří.

Pole **Korekce LiDARu (°)** se pro každý nový plynulý sken uloží jako
`theta_zero`. Přičítá se k úhlu paprsku před výpočtem XYZ, nijak nemění
pohyb motoru. Pro původní uchycení S9 vychází odhad `--theta-zero 103`
při `--theta-sign 1` z rovinných ploch v šesti průjezdech. Po přemontování
senzoru úhel znovu ověř. Výchozí hodnota serveru pro jiná uchycení je 0°.
Úhel nemůže opravit chybu polohy středu LiDARu vůči ose motoru.

S9 se čte průběžně. Každý platný bod dostane odhad času měření podle
času příjmu UART, délky rámce a RPM, spárovaný s historií skutečně
odeslaných STEP impulsů a znaménkem směru. Není to hardwarová časová
synchronizace ani enkodérová poloha. Prozatím může být mračno přibližné;
ztracené kroky či vůle narušují registraci průjezdů. Metadata uvádějí
počet průjezdů, rámců, bodů bez dostupné historie a použitý profil.
Body se průběžně ukládají do CSV, PLY vzniká po dokončení/STOP.

### High Density

Zapni **High Density**, zvol základ 50 STEP/s, 20 průjezdů, rozsah 180°
a korekci podle konkrétní montáže. Při 3200 STEP/otáčku vychází odhad pohybu
14 min 41 s plus zpracování. LiDAR běží nepřetržitě. Pi opakuje pořadí
50, 53, 47, 51, 49 a 52 STEP/s, aby následující průjezdy nevzorkovaly
stejné dráhy. Přesné proložení paprsků není zaručené. Změna základu škáluje
všechny rychlosti ve stejném poměru. Při pohybu tam a zpět se na obou koncích každého průjezdu
použije lineární rampa podle počtu mikrokroků, nejvýše do půlky průjezdu.
Každý průjezd HD začíná a končí na polovině cílové rychlosti (1 až 100 STEP/s).
Pro točnu platí [plynulé přechody 360°](RPI_V2.md).
V metadatech HD použij seznam `pass_speeds` pro cílové rychlosti, `motor_profile` popisuje
první průjezd. Zbývající čas vychází z vydaných STEP a plánu, při rampě
je odhad v rámci aktuálního průjezdu lineární. Nezahrnuje dobu exportu.

Po dokončení plynulého skenu se vypne motor, uloží se plný PLY a teprve poté se spustí
filtr. V každé krychli o zvolené hraně 3, 5, 10 nebo 20 mm průměruje souřadnice a kvalitu alespoň
dvou bodů. Osamocené body vynechá, takže může ztratit jemné detaily.
Částečný sken po STOP se uloží bez filtru. Nech místo na CSV, PLY,
filtrovaný soubor a dočasnou databázi SQLite ve složce skenu.

### Sken po zamknutí telefonu

**Pokračovat i bez prohlížeče** je ve webu při otevření zaškrtnuté.
Při potvrzení plynulého skenu předá web Pi celý konečný plán. Zamknutí
telefonu, zavření stránky ani odpojení Wi-Fi jej nepřeruší. Po návratu
otevři stejnou adresu z telefonu či notebooku. Stav a STOP fungují i z jiné
relace. Bez připojení nelze odeslat STOP. Zůstaň u zařízení s dostupným
fyzickým odpojením napájení motoru. Server musí po celou dobu běžet na Pi.
Při spuštění přes SSH použij službu nebo `nohup` s přesměrovanými vstupy
a výstupy. Zavření okna SSH může jinak ukončit samotný server.

Při vypnuté volbě, u ručních testů a starého API zůstává limit 5 sekund
bez zprávy z původního prohlížeče. API vyžaduje pro nezávislý sken explicitně
`background: true` na `/api/sweep`. Režim HD zapíná `high_density: true`
a základ nastaví `hd_speed`. Výpadek platných dat LiDARu, STOP, aktivní
koncové spínače při zapojené ochraně a dohled motorového procesu zůstávají
účinné i bez prohlížeče.

Každý sken je v nové složce `~/hanzscan-data/`:
- `points.csv` průběžně ukládané XYZ, raw kvalita, oba úhly, vzdálenost;
- `metadata.json` GPS a přesnost, náklon při začátku, stav, počty;
- `scan.ply` po dokončení nebo řízeném STOP, včetně částečného výsledku.
- `color.ply` všechny body s barvou podle výšky (−2 až +2 m) nebo vzdálenosti (0 až 4 m). Mimo rozsah se barva zastaví na kraji stupnice.
- `filtered.ply` po úspěšné filtraci, ve webu jako **PLY · filtr**.

Při výpadku napájení může poslední zápis zůstat neúplný; CSV předchozích
řezů zůstává, PLY nemusí vzniknout. V UI stáhneš aktuální PLY/JSON;
starší záznamy zůstávají na Pi. Skeny se později spojí v CloudCompare
podle překryvu. GPS je jen přibližná počáteční poloha, ne přesná registrace.
Barvy jsou výpočtové. Propojení s kamerou zůstává další etapou.

## Návrh HW V2

Pevná vodováha V1 nadále měří základnu. U V2 může být IMU pevně spojená
s nosičem LiDARu. Před dynamickými korekcemi bude třeba změřit orientaci
a polohu IMU vůči optice, časově svázat měření a oddělit zrychlení při otáčení
od gravitace. Pro nezávislou referenci polohy počítej s enkodérem na ose.

Jednosměrná rotace by mohla omezit vliv vůle při obratu. Porovnej stejnou
rychlost a dobu snímání v obou režimech. Nejprve vyřeš všechny přechody
mezi otočnou a pevnou částí včetně napájení, dat a fyzického zastavení.
Možností je napájení i počítač přímo na otočné sestavě s bezdrátovým
ovládáním. Profil `--verified-travel` nadále vynucuje nejvýše 180° na průjezd.

Ověření: hostitelské testy pokrývají dekodér, náklon, geometrii, omezení
pohybu, stop, RGB, export i ochranu příkazů proti požadavkům z jiné webové stránky. Ověření fyzického GPIO, MPU,
motorizované mechaniky, AP a skutečného měření na RPi zatím čeká.
