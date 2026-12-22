# Elektronika HanzScan 3D v1

Určeno pro standardní **Seeed Studio XIAO ESP32-S3** (3,3V logika),
ETA Raggio `LD00_L7_PWR_TRANS_180828`, motor **US-17HS4023** a A4988 typu Pololu carrier.
Není to ověřený výrobní návrh PCB. Nezaměňovat údaje vysavače 360 S9:
14,4 V na jeho štítku je napájení celého vysavače, nikoli LiDARu.

## Blokové schéma napájení a signálů

```mermaid
flowchart LR
  USB["USB-C 5 V (XIAO)"] --> X["XIAO ESP32-S3"]
  L5["Ověřený 5 V zdroj"] --> L["ETA LD00_L7"]
  MPS["Motorový zdroj, návrh 12 V DC"] --> F["Pojistka + fyzický vypínač VMOT"]
  F --> A["A4988 + 100 µF u VMOT"]
  X -->|3V3 VDD, STEP, DIR, EN| A
  A -->|1A/1B + 2A/2B| M["US-17HS4023, 2 cívky"]
  L -->|"TX → ověřená 3,3V úroveň → D7"| X
  X <-->|"I²C D4/D5 (volitelné)"| I["MPU6050"]
  BTN["START/STOP (NO)"] -->|"D10"| X
  R5["Regulovaných 5 V (LED)"] --> RGB["WS2812B, 1 pixel"]
  R5 --> H["74AHCT125"]
  X -->|"D6"| H -->|"330–470 Ω"| RGB
  S["Dva NC koncové spínače"] -->|"D8/D9"| X
  G["Společná GND všech nízkonapěťových větví"] --- X
  G --- L
  G --- A
  G --- I
  G --- RGB
  G --- H
  G --- BTN
  X <-->|"lokální Wi-Fi"| P["Mobil / notebook"]
```

USB-C napájí XIAO, ověřená 5V regulovaná větev LiDAR a/nebo RGB
(při dostatečném proudu a filtraci), VMOT pouze driver. Nespojovat
výstupy nezávislých zdrojů 5 V ani je nepřivádět zpět do USB-C;
společná je GND. Pro celé zařízení lze použít společný hlavní vypínač
před příslušnými zdroji, samostatný vypínač VMOT musí být po ruce. Pro přenosnou verzi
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
| D6 | GPIO43 | RGB WS2812B DIN přes 74AHCT125 | 5V převod úrovně, sériový odpor |
| D7 | GPIO44 | ověřený TX LiDARu | RX, 115200 8N1 |
| D8 | GPIO7 | limit MIN (NC) | COM→GND, NC→D8; 10 kΩ na 3V3 |
| D9 | GPIO8 | limit MAX (NC) | COM→GND, NC→D9; 10 kΩ na 3V3 |
| 3V3 | — | A4988 VDD | pouze logika driveru |
| GND | — | společná GND | logika, oba zdroje, LiDAR, IMU |
| D10 | GPIO9 | START/STOP NO tlačítko | COM→GND, NO→D10; 10 kΩ na 3V3 |
| D2 | GPIO3 | volný | nevyužívá se |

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
UART1 je pouze přijímací; D6 je vyhrazen pro RGB. Neposíláme žádný povel LiDARu.
Nevíme, zda stejný postup roztočení platí pro jinou revizi tohoto modulu.

### US-17HS4023 + A4988

Motor je označen US-17HS4023. Běžné varianty 17HS4023 jsou NEMA 17
(čelo 42 × 42 mm, délka přibližně 23 mm, hřídel 5 mm), 1,8°/krok
(200 kroků/otáčku). Například [Olimex 17HS4023](https://www.olimex.com/Products/Robot-CNC-Parts/StepperMotors/SM-17HS4023/)
uvádí 0,7 A/fázi a 0,14 N·m přídržného momentu. Jiné varianty mohou
mít jiné parametry; **přesný prefix US nemáme potvrzený**. Rozměry,
jmenovitý proud, krok a kabely ověř podle štítku/datasheetu a měření.

Přímá spojka a 1/16 mikrokroku: 3200 impulzů/otáčku, 1600 na 180°,
nominálně 0,1125°/impulz (ne zaručená přesnost).

| Svorka A4988 | Zapojení |
|---|---|
| 1A, 1B | Dva vodiče první cívky US-17HS4023 |
| 2A, 2B | Dva vodiče druhé cívky US-17HS4023 |
| VMOT, GND | Jištěný motorový zdroj, návrh 12 V DC |
| VDD, GND | XIAO 3V3, společná zem |
| STEP, DIR, !EN | D0, D1, D3 (10k pull-up na EN) |
| MS1, MS2, MS3 | 3V3 (1/16 kroku) |
| !RESET, !SLEEP | 3V3 dle modulu |

Páry cívek určuj ohmmetrem, ne barvou. Motor se nepřipojuje přímo
na 12 V. Pro Pololu A4988 platí Vref = 8 × Imax × Rsense. Je-li
výslovně ověřen motor 0,7 A/fázi a odpor R100 = 0,1 Ω,
horní příklad je 0,56 V; s R050 = 0,05 Ω je 0,28 V.
Začni na nižším proudu a dolaď podle zátěže, teploty a jmenovitého
limitu. Vref není univerzální hodnota: klony a jiné revize se liší.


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

### Ovládací panel: jedno tlačítko + RGB

**Tlačítko:** momentové NO (normálně rozpojené, nikoli aretační),
COM na GND, NO na D10. D10 má interní pull-up; doporučený externí
10 kΩ na 3V3, zejména s delším vedením. Softwarový debounce 30 ms.
Držení při zapnutí nesmí spustit motor. Stisk během skenu vypne EN,
s latencí zpracování firmware (včetně HTTP); nejde o hardwarovou STOP pojistku. Nový START potřebuje potvrzenou
nulu, funkční LiDAR, uzavřené NC limity a výslovné povolení na
otevřené stránce (obnovovaná 2,5s platnost). Další stisk sken zastaví.

**LED:** jeden adresovatelný WS2812B/NeoPixel, nikoli čtyřpinová
RGB dioda. Napájení 5 V a společná GND. Převodník 74AHCT125
napájený 5 V (AHCT akceptuje 3,3V vstup; běžný HC není náhrada).

| Signál | Zapojení |
|---|---|
| D6/GPIO43 | 74AHCT125 1A (pin 2) |
| 1!OE (pin 1) | GND (aktivní LOW) |
| 1Y (pin 3) | 330–470 Ω → DIN WS2812B, odpor blízko LED |
| VCC (pin 14), GND (pin 7) | regulovaných 5 V, GND; 100 nF u IO |
| WS2812B 5V, GND | regulovaných 5 V, GND |
| WS2812B DOUT | nezapojen |
| Ostatní vstupy AHCT125 | A na GND, !OE na 5 V; Y nezapojen |

U LED použij 100 nF podle modulu a při samostatném zdroji
s dlouhými vodiči doporučený 500–1000 µF na 5V větvi, dimenzovaný
na napětí. Nenapájej DIN, když LED není napájena.
D6 je zároveň bootovací UART TX; při resetu může LED krátce
probliknout. RGB je informativní, nikdy bezpečnostní signalizace.
[NeoPixel – zapojení](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices).

| RGB | Význam |
|---|---|
| Bílá při startu / pomalu bliká | Inicializace / pohyb zamčen ve firmware |
| Modrá bliká / svítí | Čeká na Wi-Fi klienta / připojen, START nepovolen |
| Zelená svítí | Fyzický START povolen (stiskni) |
| Oranžová pulzuje | Sken probíhá (i čekání na potvrzení řezu) |
| Zelená bliká | Sken dokončen, nutná nová ruční nula |
| Červená | STOP, chyba nebo rozpojený koncový spínač |

Funkce lze jednotlivě vypnout v config_local.h přes
SCAN_PANEL_BUTTON_ENABLED 0 a SCAN_RGB_ENABLED 0.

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
| US-17HS4023 | uživatel má; proud a rozměry ověřit |
| A4988 | použit dříve; zkontrolovat motorovou dimenzi |
| MPU6050 | volitelné; dříve použit |
| 2× NC mikrospínač + 1× NO tlačítko + 4× 10kΩ | potřeba ověřit dostupnost |
| WS2812B (1 pixel), 74AHCT125, 330–470 Ω, kondenzátory | doplnit panel |
| Elektrolyt min. 100 µF, zdroje, pojistka, vypínač | dimenzovat po měření |
| Otočná základna, ložisko, stativ, spojka, držák a kabelová smyčka | navrhnout dle rozměrů |
| Převodník logických úrovní UART / I²C | podle měření |

Nedívat se do laserového okénka, neotvírat optickou jednotku.
