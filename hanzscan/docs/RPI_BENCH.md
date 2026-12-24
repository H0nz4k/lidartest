# HanzScan V1 – Raspberry Pi 3B+ (stolní prototyp)

Datum 24. 12. 2026. **Motorový test uživatel provedl úspěšně**, včetně
rychlejší varianty s plynulým rozjezdem a brzděním. LiDAR S9 byl dříve
ověřen přes USB–UART na RPi. Souběžné měření, MPU na tomto Pi, mechanika,
skutečný úhel a kompletní 3D scan zatím čekají na ověření.
Toto je samostatný stolní postup; XIAO firmware a produkční HUB se nemění.

## Zapojení HW-134A (A4988) + US-17HS4023

| HW-134A | RPi 3B+ / napájení | Poznámka |
|---|---|---|
| ENABLE (!EN) | BCM25 / fyzický pin 22 | aktivní LOW, doporučený externí 10 kΩ pull-up na 3,3 V; pro spolehlivé vypnutí po uvolnění GPIO nutný |
| STEP | BCM23 / fyzický pin 16 | impulzy |
| DIR | BCM24 / fyzický pin 18 | směr |
| VDD, RESET, SLEEP | 3,3 V / pin 1 | RESET a SLEEP HIGH |
| GND (oba vývody driveru) | pin 6 GND + mínus motorového zdroje | společná zem |
| VMOT | externí 14–15 V DC na stole | změřeno 15 V; 100 µF / 35 V přímo mezi VMOT (+) a GND (−), krátké vodiče |
| MS1, MS2, MS3 | 3sekční DIP mezi MSx a 3,3 V | OFF = LOW díky interním pull-down; ON = HIGH |
| 1A–1B | první cívka | naměřeno 3,8 Ω |
| 2A–2B | druhá cívka | naměřeno 3,8 Ω |

RPi napájej samostatně regulovanými 5 V přes vlastní napájecí vstup.
VMOT nikdy nepřipoj na 3,3 V či 5 V RPi. U baterie platí
[POWER_4S.md](POWER_4S.md), ochrana a jištění zůstávají neověřené.
Před manipulací vypni obě napájení, odpoj zdroj a vyčkej vybití
kondenzátoru. Motor nikdy nezapojuj nebo neodpojuj při zapnutém driveru.
Tento test nepoužívej s namontovanou otočnou konstrukcí bez ověřeného
mechanického rozsahu, dorazů, kabelů a dostupného vypínače VMOT.

### Schéma spojů (logické sítě, nikoli fyzické rozmístění PCB)

```mermaid
flowchart LR
  P["RPi 3B+ (samostatné 5 V napájení)"]
  D["HW-134A A4988"]
  M1["Vinutí 1 — 3,8 Ω"]
  M2["Vinutí 2 — 3,8 Ω"]
  V["Externí 14–15 V DC"]
  C["100 µF / 35 V, polarita + na VMOT"]
  G["Společná GND"]
  S["DIP 3 sekce"]
  P -->|"pin 16 / BCM23 → STEP"| D
  P -->|"pin 18 / BCM24 → DIR"| D
  P -->|"pin 22 / BCM25 → EN (LOW)"| D
  P -->|"pin 1 / 3,3 V → VDD, RESET, SLEEP"| D
  P -->|"pin 1 / 3,3 V"| S
  S -->|"MS1, MS2, MS3"| D
  V -->|"+"| D
  V ---|"+"| C
  V ---|"−"| G
  C ---|"−"| G
  D ---|"oba GND"| G
  P ---|"pin 6"| G
  D ---|"1A + 1B"| M1
  D ---|"2A + 2B"| M2
```

Externí 10 kΩ mezi EN a 3,3 V drží výstupy vypnuté při resetu a po
ukončení GPIO procesu. Ověřit jeho skutečné osazení; software sám
není hardwarový bezpečnostní obvod.
DIP lze osadit jako 3 samostatné spínače s jednou společnou 3,3V
stranou; nepřipoj zároveň MSx natvrdo na GND. Přepínej bez napájení.

| MS1 | MS2 | MS3 | --microsteps | Impulzů / 360° | Nominální úhel |
|---|---|---|---:|---:|---:|
| OFF | OFF | OFF | 1 | 200 | 1,8° |
| ON | OFF | OFF | 2 | 400 | 0,9° |
| OFF | ON | OFF | 4 | 800 | 0,45° |
| ON | ON | OFF | 8 | 1600 | 0,225° |
| ON | ON | ON | 16 | 3200 | 0,1125° |

Hodnoty předpokládají 1,8° motor, přímý pohon a žádné vynechané kroky.
Mikrokroky nejsou záruka absolutní úhlové přesnosti.
Na běžném A4988 jsou dvojice značeny také A1–B1 a A2–B2;
číslo značí vinutí. Ověřit na potisku konkrétní desky.
Variantu šestipinového konektoru motoru 1–4, 3–6 nelze pro prefix US
zaručit; rozhoduje ohmmetr. Při vypnutém napájení ověř průchodnost
až od patice driveru ke konektoru, ne pouze samotné vinutí.
V praktickém testu byl prvotní problém právě nepropojený motorový
konektor na ručně vyrobené desce.

## Proud

HW-134A s R100 (0,1 Ω): VREF = 8 × Imax × Rsense = 0,8 × Imax.
Uživatel naměřil 0,389 V (~0,486 A) před nastavením. Pro plynulejší
test byl doporučen cíl **0,48 V / 0,60 A**; konečná naměřená hodnota
po změně nebyla sdělena. Nezvyšovat proud bez ověření jmenovitého
proudu konkrétní varianty motoru, sledovat teplotu.
Nastavení měřit mezi VREF (střed trimru) a GND, motor odpojený,
logika napájena, EN HIGH. Před opětovným připojením vypnout napájení.
Tento výpočet neplatí pro DRV8825. Referenční dokumentace:
[Pololu A4988](https://www.pololu.com/product/1182).

## Motorový test

Na testovacím RPi, nikoliv na HUBu, z kořene repozitáře:

```bash
sudo apt install -y python3-gpiozero python3-lgpio
python3 hanzscan/tools/motor_test.py
```

Bez `--run` se pouze vypíše plán bez GPIO a pohybu.
S volným motorem, DIP všemi na ON a ověřeným EN pull-up:

```bash
python3 hanzscan/tools/motor_test.py --run
pinctrl set 25 op dh
```

Výchozí profil odpovídá uživatelsky úspěšnému testu: 3200 impulzů
tam a zpět, 300→3200→300 impulzů/s, ramp 800, pauza 0,5 s.
Teoretické maximum je 60 ot/min; Python/Linux negarantuje časování.
S volným motorem lze zkusit menší úhel a pomalejší profil:

```bash
python3 hanzscan/tools/motor_test.py --run --degrees 90 --max-speed 1600
pinctrl set 25 op dh
```

Parametr `--microsteps` musí souhlasit s DIP, skript přepínače
nečte. Když se použije plný krok, rychlostní výchozí hodnoty jsou
automaticky úměrně nižší. Ctrl+C vypne EN v finally; uvolnění GPIO
vyžaduje externí pull-up. Fyzický vypínač VMOT je nezávislá ochrana.
Skript je pouze volný motorový bench test, ne řídicí program pro 3D scan;
neobsahuje koncové spínače, homing ani kontrolu skutečného úhlu.

## MPU-6050 (další krok, na RPi 3B+ zatím neověřeno)

| MPU-6050 | RPi 3B+ (fyzický pin) |
|---|---|
| SDA | pin 3 / BCM2 / SDA1 |
| SCL | pin 5 / BCM3 / SCL1 |
| GND | pin 6 / společná zem |
| AD0 | GND / adresa 0x68 |
| VCC | podle ověřené desky; viz níže |
| INT, XDA, XCL | nezapojovat |

Dříve uživatel fyzicky použil RPishop MPU-6050 (TIB078) s VCC 3–5 V
na RPi4: na 5 V fungoval, ale ne na 3,3 V. Pokud je to skutečně stejný
ověřený modul, VCC lze napájet z pinu 2 (5 V), nejprve **bez SDA/SCL**
a ověřit, že SDA/SCL mají maximálně 3,3 V. U jiného modulu ověř
pinout, regulátor a pull-upy; nepřipojuj neověřené 5 V k I²C.
Viz [původní postup MPU](../../docs/MPU6050.md). I²C používá jiné
GPIO než motor, takže se piny nekříží.

```bash
sudo raspi-config nonint do_i2c 0
sudo apt install -y i2c-tools python3-smbus
i2cdetect -y 1
python3 tools/imu_test.py --seconds 15
```

Očekáváme adresu 0x68 (nebo 0x69 s AD0 HIGH). Skript spusť až po
úspěšné detekci. Prvních 2,5 s drž senzor v klidu.
Pro relativní odhad natočení osy skeneru umísti čidlo pevně na
motoricky natáčenou nosnou část (nikoli na rychle rotující vnitřní
věžičku LiDARu), osu Z srovnej se svislou osou otáčení.
Gyro Z není absolutní enkodér a při integraci driftuje. Krokové
počítání zůstává pracovní referencí, MPU slouží jako kontrola pohybu;
vyžaduje synchronizaci, kalibraci a ověření proti mechanickému úhlu.
Motor a MPU nejprve testovat samostatně, potom souběžně. Pro kompletní
3D sken s RPi a S9 je další etapou sběr časovaných řezů a motorových
poloh + kontrolní data IMU; původní XIAO sketch zatím neměníme.
