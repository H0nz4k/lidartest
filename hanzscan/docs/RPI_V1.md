# HanzScan V1 — Raspberry Pi 3B+ + S9

Samostatný webový ovladač bez XIAO a bez internetu. Nezasahuje do
starého RPi radaru ani firmware XIAO. Před nasazením ověř hardware.

## Zapojení (BCM / fyzické piny)

| Funkce | BCM | Pin |
|---|---:|---:|
| A4988 STEP | 23 | 16 |
| A4988 DIR | 24 | 18 |
| A4988 ENABLE (LOW = aktivní) | 25 | 22 |
| RGB R | 17 | 11 |
| RGB G | 27 | 13 |
| RGB B | 22 | 15 |
| MPU-6050 SDA | 2 | 3 |
| MPU-6050 SCL | 3 | 5 |
| Volitelný NC konec 1 | 5 | 29 |
| Volitelný NC konec 2 | 6 | 31 |
| 3,3 V | — | 1 |
| GND | — | 6, 9, 14 |

RGB: běžná čtyřvývodová LED se společnou **katodou na GND**.
Každý barevný vývod přes **vlastní 330–470 Ω rezistor** na příslušný GPIO.
Při společné anodě připoj společný vývod na 3,3 V (nikdy 5 V) a přidej
`--common-anode`. Pořadí nožiček zjisti podle konkrétní LED; nejde o
WS2812/NeoPixel. Před spuštěním vypni případný starý Wi-Fi blink skript
používající GPIO17. Žádné jiné služby nepřepisujeme.

| RGB | Stav |
|---|---|
| Žlutá pomalu bliká | Čeká na autorizovaný telefon |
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
softwarový STOP není nouzový vypínač. Nepřipojuj motor pod napětím.
S9 přes CP2102 USB RX (TX LiDARu na RX převodníku; ověř logickou úroveň).
Napájej S9 stabilními 5 V s odpovídající proudovou rezervou, ne z
neověřeného výstupu převodníku. RPi samostatný regulovaný 5 V zdroj.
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
i2cdetect -y 1
mkdir -p ~/.config/hanzscan
(umask 077; test -s ~/.config/hanzscan/control-key || python3 -c 'import secrets; print(secrets.token_hex(8))' > ~/.config/hanzscan/control-key)
cat ~/.config/hanzscan/control-key
# První start pouze diagnostika, bez ovládání driveru:
python3 hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --key-file ~/.config/hanzscan/control-key --imu --rgb
```

Otevři `http://IP_RPI:8768/` z telefonu na soukromé domácí síti.
Vlož ovládací klíč. Pokud je připravená mechanika a ověřené zapojení,
ukonči diagnostiku Ctrl+C a spusť:

```bash
python3 hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --key-file ~/.config/hanzscan/control-key --imu --rgb --allow-motion --max-angle 10
```

Nejdříve ověř klidovou vodováhu, nastav mechanickou nulu při odpojeném
VMOT, zkontroluj volnou dráhu a znovu zapni VMOT. Na telefonu potvrď nulu.
Test osy jede tam a zpět o zadaný úhel. Sken zastaví na konci bez návratu.
Každý nový test/sken vyžaduje novou mechanickou nulu. První rozsah je 10°.
Po ověření skutečného převodu, směru, kabelů a NC spínačů lze zvyšovat
rozsah s `--limits --max-angle 180`; nikdy před ověřením obou konců.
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
HTTP + ovládací klíč je určen pouze pro vlastní chráněnou WPA2 síť.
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
ExecStart=/usr/bin/python3 /opt/lidar/lidartest/hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 --key-file /home/bird/.config/hanzscan/control-key --imu --rgb
Restart=on-failure
UMask=0077

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now hanzscan-v1.service
systemctl status hanzscan-v1.service --no-pager
```

## Sken a data

LiDAR dekóduje jen příchozí UART, neposílá příkazy. Na každé poloze
vyčká 350 ms a odečte jednu celou otáčku mezi dvěma nulami. Při ztrátě
telefonu zastaví pohyb po nejvýše 5 s od posledního heartbeat plus
doba právě probíhajícího impulzu/IO; pouze softwarová pojistka.
Při ztrátě platných dat zastaví po časovém limitu. Udržuj stránku v
popředí a displej aktivní. Není to autonomní terénní SLAM.

Každý sken je v nové složce `~/hanzscan-data/`:
- `points.csv` průběžně ukládané XYZ, raw kvalita, oba úhly, vzdálenost;
- `metadata.json` GPS a přesnost, náklon při začátku, stav, počty;
- `scan.ply` po dokončení nebo řízeném STOP, včetně částečného výsledku.

Při výpadku napájení může poslední zápis zůstat neúplný; CSV předchozích
řezů zůstává, PLY nemusí vzniknout. V UI stáhneš aktuální PLY/JSON;
starší záznamy zůstávají na Pi. Skeny se později spojí v CloudCompare
podle překryvu. GPS je jen přibližná počáteční poloha, ne přesná registrace.
Kamera/obarvení bodů je budoucí etapa.

Ověření: hostitelské testy pokrývají dekodér, náklon, geometrii, omezení
pohybu, stop, RGB, export i autentizaci. Ověření fyzického GPIO, MPU,
motorizované mechaniky, AP a skutečného měření na RPi zatím čeká.
