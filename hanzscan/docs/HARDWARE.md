# Elektronika HanzScan 3D v1

Určeno pro standardní **Seeed Studio XIAO ESP32-S3** (3,3V logika),
ETA Raggio `LD00_L7_PWR_TRANS_180828` a A4988 typu Pololu carrier.
Není to ověřený výrobní návrh PCB. Nezaměňovat údaje vysavače 360 S9:
14,4 V na jeho štítku je napájení celého vysavače, nikoli LiDARu.

## Blokové schéma napájení a signálů

```mermaid
flowchart LR
  USB["USB-C 5 V (XIAO)"] --> X["XIAO ESP32-S3"]
  L5["Ověřený 5 V zdroj"] --> L["ETA LD00_L7"]
  MPS["Motorový zdroj 8–35 V dle driveru"] --> F["Pojistka + fyzický vypínač VMOT"]
  F --> A["A4988 + 100 µF u VMOT"]
  X -->|3V3 VDD, STEP, DIR, EN| A
  A -->|1A/1B + 2A/2B| M["Bipolární motor"]
  L -->|"TX → ověřená 3,3V úroveň → D7"| X
  X <-->|"I²C D4/D5 (volitelné)"| I["MPU6050"]
  S["Dva NC koncové spínače"] -->|"D8/D9"| X
  G["Společná GND všech nízkonapěťových větví"] --- X
  G --- L
  G --- A
  G --- I
  X <-->|"lokální Wi-Fi"| P["Mobil / notebook"]
```

Všechny kladné napájecí větve jsou oddělené. USB-C napájí pouze XIAO,
samostatných 5 V pouze LiDAR; VMOT pouze driver. Pro přenosnou verzi
lze později navrhnout společnou baterii, jištění, regulátor a nabíjení
podle skutečného odběru. V1 neřeší vlastní Li-ion nabíjecí obvod.

## Pinout XIAO

| Pad XIAO | ESP32-S3 | Připojení | Poznámka |
|---|---:|---|---|
| D0 | GPIO1 | A4988 STEP | výstup, 3,3 V |
| D1 | GPIO2 | A4988 DIR | výstup, 3,3 V |
| D3 | GPIO4 | A4988 !EN | 10 kΩ na 3V3, aktivní LOW |
| D4 | GPIO5 | MPU6050 SDA | volitelné, pull-up pouze 3,3 V |
| D5 | GPIO6 | MPU6050 SCL | volitelné, pull-up pouze 3,3 V |
| D6 | GPIO43 | nezapojovat | UART TX není potřeba |
| D7 | GPIO44 | ověřený TX LiDARu | RX, 115200 8N1 |
| D8 | GPIO7 | limit MIN (NC) | COM→GND, NC→D8; 10 kΩ na 3V3 |
| D9 | GPIO8 | limit MAX (NC) | COM→GND, NC→D9; 10 kΩ na 3V3 |
| 3V3 | — | A4988 VDD | pouze logika driveru |
| GND | — | společná GND | logika, oba zdroje, LiDAR, IMU |
| D2, D10 | — | volné | nevyužívají se |

Použití Sense s kamerou/SD je mimo tento pinout. Pinout ověřen v
[oficiální wiki Seeed](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/).

### ETA Raggio UART

Na původní desce vysavače byl konektor RADAR označen RX, TX, GND, +.
**RX na té desce není automaticky RX modulu**; mohl přijímat TX LiDARu.
Nejprve pasivně znovu identifikuj skutečný TX a jeho nejvyšší logickou
úroveň osciloskopem, podle potřeby vlož vhodný převodník/přizpůsobení
na 3,3 V. Bez tohoto ověření nepřipojovat D7. Jestliže je výstup
prokazatelně 3,3V CMOS, lze jej připojit přímo ke D7.
5 V pouze na dříve ověřený napájecí vstup modulu, ne na signál.
D6/TX XIAO fyzicky ponech volný. Neposíláme žádný povel LiDARu.
Nevíme, zda stejný postup roztočení platí pro jinou revizi tohoto modulu.

### A4988 (bipolární motor)

- VDD→3V3, logická GND→GND. !RESET a !SLEEP spojit a připojit na 3V3
  (přesně dle carrieru). !EN→D3 a **externí 10k pull-up na 3V3**,
  aby výstupy driveru zůstaly vypnuté i při bootu/resetu XIAO.
- MS1/MS2/MS3→3V3 pro 1/16 mikrokroku, jen pokud odpovídá konkrétní
  desce a `SCAN_STEPS_PER_REV`. Při jiném nastavení hodnotu změnit.
- VMOT a jeho GND→samostatný zdroj v povoleném rozsahu carrieru
  (Pololu A4988 8–35 V), například 12 V jen po ověření motoru a driveru.
  U VMOT nejméně 100 µF elektrolyt (správná polarita, napěťová rezerva
  proti zdroji a špičkám), krátké vodiče. Pojistka dle vodičů/zdroje.
- Cívka A→1A/1B, cívka B→2A/2B. Páry zjistit ohmmetrem **bez napětí**.
- Před připojením motoru nastav proudový limit podle konkrétní
  desky, hodnoty Rsense a jmenovitého proudu motoru. Neodhadovat z velikosti
  motoru; u klonů se hodnota Vref může lišit. A4988 nemusí většímu motoru
  proudově vyhovovat. V takovém případě použij kompatibilní dimenzovaný
  STEP/DIR driver, po kontrole vstupů a EN polarity.
- Nikdy neodpojuj motorové vodiče pod napětím. Fyzický vypínač VMOT
  musí být na dosah a nezávislý na webu. Osa musí být mechanicky
  vyvážená/zajištěná, protože po STOP se ztratí přídržný moment.
- Koncové spínače NC jsou softwarová doplňková ochrana, ne certifikovaný
  hardwarový bezpečnostní obvod. Doporučené mechanické dorazy bez
  namáhání kabelu a přímé fyzické odpojení napájení.

Zdroj: [Pololu A4988 carrier – zapojení, proudový limit a LC špičky](https://www.pololu.com/product/1182).

### MPU6050 (volitelné)

Připoj pouze modul ověřený pro napájení a I²C logiku 3,3 V,
SDA/SCL podle tabulky, AD0→GND (adresa 0x68), GND společná.
Náš dřívější modul měl VCC 5 V na RPi a I²C 3,3 V; pro XIAO ověř
regulátor a pull-upy konkrétní desky. Je-li potřebných 5 V, použij
regulovanou větev a bezpečný převod úrovní, ne 5V pull-up na XIAO.
Při `SCAN_MPU_ENABLED 1` firmware čte klidové raw XYZ akcelerometru
(při skenu nečte, aby neblokoval pohyb). Z gravitace nelze určit yaw;
geometrie teď používá motorové kroky, ne záznam gyra.

## Kusovník

| Součástka | Stav |
|---|---|
| XIAO ESP32-S3 | uživatel má |
| ETA Raggio LD00_L7 | ověřený UART, uživatel má |
| Větší bipolární krokový motor | uživatel má; typ / proud doplnit |
| A4988 | použit dříve; zkontrolovat motorovou dimenzi |
| MPU6050 | volitelné; dříve použit |
| 2× NC mikrospínač + 3× 10kΩ | potřeba ověřit dostupnost |
| Elektrolyt min. 100 µF, zdroje, pojistka, vypínač | dimenzovat po měření |
| Otočná základna, ložisko, stativ, spojka, držák a kabelová smyčka | navrhnout dle rozměrů |
| Převodník logických úrovní UART / I²C | podle měření |

Nedívat se do laserového okénka, neotvírat optickou jednotku.
