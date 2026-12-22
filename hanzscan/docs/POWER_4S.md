# Přenosné napájení HanzScan – BYD 4S2P z 360 S9

## Akumulátor identifikovaný ze štítku

| Údaj | Hodnota |
|---|---|
| Výrobce | BYD COMPANY LIMITED |
| Model podle fotografie | N021-4S2P (ověřit štítek před výrobou protikonektoru) |
| Chemie | Li-ion, 4S2P |
| Nominální napětí | 14,4 V |
| Nominální kapacita | 5200 mAh |
| Jmenovitá kapacita | 5000 mAh |
| Jmenovitá energie | 72 Wh |
| Limit nabíjecího napětí | 16,8 V |
| Konektor | čtyřpinový, přesné funkce pinů a BMS dosud neověřeny |

Použít jedině nepoškozený akumulátor s prokazatelně funkční ochranou
jednotlivých sériových skupin proti přebití, podvybití, zkratu a nadproudu;
ověřit ochranu při nabíjení, teplotní dohled a způsob balancování.
Ze čtyř vodičů samotných nelze odvodit BMS ani funkci dalších pinů.
Neotvírat smršťovací obal, neobcházet ochrany, neměřit odpor na živých
bateriových silových pinech a nezkratovat je sondami; vyhledat dokumentaci
nebo původní zapojení vysavače. Napětí mezi kandidátními piny změřit
bezpečně přes vhodný protikonektor a zkontrolovat polaritu.
Při poškození nebo podezření na vadný či hluboce vybitý pack nepoužívat.

## Provoz na baterii

```mermaid
flowchart TD
 B["BYD 4S2P · 14,4 V · max 16,8 V"] --> PROT["Ověřená ochrana 4S + správný chráněný výstup P+/P-"]
 PROT --> F["Pojistka DC co nejblíže P+"]
 F --> SW["Hlavní vypínač DC"]
 SW --> M["Fyzický vypínač VMOT + kondenzátor 100–220 µF / 35 V"]
 M --> A["A4988 VMOT → US-17HS4023"]
 SW --> BUCK["DC/DC buck 5 V / 3 A"]
 BUCK --> L["S9 +5V, GND"]
 BUCK --> X["XIAO přes USB-C (pouze 5 V)"]
 BUCK --> RGB["WS2812B + AHCT125"]
 X -->|"3,3 V logika"| A
 L -->|"TX → vhodná 3,3V úroveň"| X
 G["Společná GND z P-"] --- A
 G --- BUCK
 G --- X
 G --- L
 G --- RGB
```

| Síť | Návrh |
|---|---|
| P+ chráněného výstupu | DC pojistka blízko baterie, ochrana polarity, hlavní DC vypínač |
| P- | společný zemní bod; neobcházet ochranu baterie připojením na článek |
| VMOT | z jištěné větve přes nezávislý motorový odpojovač, max. 16,8 V |
| C u VMOT | 100–220 µF / 35 V, přímo mezi VMOT/GND, krátké vodiče, polarita |
| Buck IN | chráněná spínaná větev, vstup alespoň do 25 V (doporučeno 30 V rezervy) |
| Buck OUT | stabilizovaných 5,0 V, návrhový trvalý proud 3 A s rezervou; měřit pod zátěží |
| 5V výstup | S9, XIAO USB-C, WS2812B, AHCT125; případná kamera až po přepočtu spotřeby |
| 3V3 XIAO | VDD A4988 a 3,3V logika, nikoli LiDAR/motor |
| Nabíjení | samostatně mimo provoz HanzScan, viz níže |

Akumulátor není stabilizovaných 14,4 V. Výstup se mění se stavem nabití;
nevybíjet pod limity jednotlivých článků stanovené výrobcem, ochrana
podvybití musí být nezávislá na XIAO. V1 firmware neměří stav baterie
ani nevykonává balancování, nabíjení nebo ochranné funkce baterie.

A4988 dle [Pololu](https://www.pololu.com/product/1182) podporuje
motorové napájení 8–35 V. 16,8 V je v rozsahu, ověřit ale skutečný
carrier, proudový limit cívek, teplotu a LC špičky; nikdy nepřipojovat
cívek přímo na baterii. K napěťovým špičkám může dojít i při nižším
napájení; elektrolyt je povinný. DC pojistku, vodiče, odpojovače,
konektory a buck dimenzovat po měření odběru při rozběhu; jako jedinou
ochranu nepoužívat pojistku nebo elektronickou pojistku místo BMS.
Vypínače a pojistka musejí mít odpovídající DC napěťovou i proudovou
zatížitelnost pro pack a jeho zkratový proud.

### USB napájení a programování

Pro přenosný provoz napájet XIAO přes USB-C z řádně realizovaného
5V USB zdroje napájeného buckem, nikoli improvizovaným připojením na CC.
Odpojit tento kabel před připojením USB notebooku.
Pokud se později využije pad 5V, zapojit ochranu proti zpětnému proudu
podle [Seeed](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/)
(správně orientovaná dioda nebo ověřený power-path). Nespojovat přímo
výstupy dvou 5V zdrojů. Dodržet společnou GND, ale nezapojovat napájené
signály na vypnutou periferii; při flashování je VMOT fyzicky vypnutý,
S9/RGB mají buď vlastní správně napájenou 5V větev nebo odpojené signály.

## Nabíjení – zatím návrh, ne ověřený nabíjecí obvod

Původní napájecí adaptér vysavače: 24 V / 2 A (výstup adaptéru).
**Nikdy nepřipojit 24 V přímo na akumulátor 4S.**
Před identifikací konektoru a funkční ochrany není nabíjení povoleno.

Preferované možnosti, v tomto pořadí:

1. Původní kompatibilní vysavač s kompletní funkční nabíjecí elektronikou,
   originálním adaptérem a dohledem teploty (bez zásahu do bezpečnostních
   obvodů). Nabíjet mimo skener. Samotný adaptér není Li-ion nabíječka.
2. Pokud je nabíjecí obvod identifikován jako samostatný OEM modul,
   ověřit skutečné schéma, řídicí signály, NTC a ukončení nabíjení
   před návrhem jeho zástavby. Hlavní desku nerozřezávat naslepo.
3. Určená 4S Li-ion CC/CV nabíječka 16,8 V, s odpovídající ochranou
   a teplotním dohledem, kompatibilní s ověřeným packem a jeho charge
   portem. Proud zvolit až podle doložené specifikace baterie/BMS,
   ne podle údaje 2 A na 24V adaptéru. Nabíjení se musí ukončit;
   obyčejný buck nastavený na 16,8 V není nabíječka.
   [Příklad řídicího čipu pro 4S: LTC4007](https://www.analog.com/en/products/ltc4007.html)
   pouze jako reference funkce CC/CV, ne hotové ověřené zapojení.

Pro první verzi nabíjet s vypnutým skenerem / odpojeným akumulátorem.
Není implementovaný power-path pro souběžné nabíjení a skenování.
Nabíjet pouze bezpečnou kompatibilní nabíječkou pod dohledem,
mimo hořlavé předměty, v rozsahu teplot výrobce.

## Orientační výdrž

Při využití 80 % jmenovitých 72 Wh je odhad (ne naměřená výdrž):
5 W → 11,5 h; 8 W → 7,2 h; 12 W → 4,8 h.
Měří se příkon na bateriovém výstupu včetně DC/DC ztrát; stárnutí článků
a nová kamera jej změní. Před terénní zkouškou změřit kapacitu packu
schváleným postupem, startovací proud a teplotu všech výkonových komponent.
