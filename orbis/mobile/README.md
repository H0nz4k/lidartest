# Orbis Scan 0.8.0 TEST

Pod náhledem vyber **Profil** a vedle něj **Upravit**. U každé předvolby lze
uložit počet otáček S9 na řez, velikost mřížky, natočení řezu a filtr
opakovaných odrazů. Obnovit vrátí tovární hodnoty vybraného profilu.

Předvolby z HanzScanu jsou přizpůsobené pro XIAO. Číslo otáček zde určuje
počet měření optickou hlavou ve stejné poloze. Neřídí otáčky celé sestavy,
rychlost STEP ani automatickou změnu směru u testu zdvojení. Rozsah osy
se vybírá samostatně, posun vyžaduje držení tlačítka. Stupnice v diagnostice
odhaduje úhel z počtu impulzů posledního pohybu, polohu neměří.

ORB2 ukládá profil a jeden výsledný řez na polohu. Při více otáčkách se
ukládá průměr vzdáleností v půlstupňových sektorech, nejvýš jeden vzorek
z každé otáčky na sektor. Volitelný filtr vyžaduje odraz ve více než
polovině otáček. Mřížka ponechá v každém řezu první bod v buňce pro
náhled a PLY. Starší ORB1 lze dál otevřít.

Orbis Scan pro Android komunikuje s XIAO ESP32-C3 výhradně přes USB.

Diagnostika má čtyři záložky. Motor obsahuje také test RGB, USB obsahuje
terminál, Čidla obsahují vodováhu a GPS a Foto umožňuje test expozice.
Při otevření aplikace se připojená deska s platným oprávněním Androidu
načte automaticky. Ruční odpojení v USB platí do nového připojení.
Fotoaparát a poloha se povolují jen při použití. Baterie telefonu a čas
odečtu se aktualizují v popředí po 30 sekundách. Data zůstávají v telefonu.

U vícenásobného profilu odhad vychází z otáček S9, počtu zbývajících řezů,
držení tlačítka, posunu a čekání na úplnou otáčku. Nezapočítává čas,
kdy uživatel čeká mezi řezy, výpadky dat ani dobu zápisu do telefonu.

Uložený sken otevři v Záznamech. Upravit změní název a projekt v lokálním
katalogu podle ID. Soubor ORB zůstane beze změny. Export nabízí samotné PLY
nebo ZIP se soubory scan.orb, scan.ply a metadata.properties (UTF-8).
Při částečném zápisu ZIP uchovává i nedokončený originál a do PLY zahrne
pouze ověřené řezy. Automatický upload na HUB není zapnutý.

Aplikace zobrazuje na hlavní ploše otáčky optické hlavy, počet přijatých
rámců a vodováhu telefonu. Klepnutím na vodováhu přepneš montáž na výšku
nebo na stole. V živém 2D náhledu ukazuje paprsek poslední přijatý směr S9.
Zobrazení vzorkuje pohyb, rychlost otáčení čti z údaje ot/min. Profily jsou
přístupné přímo pod mapou. Průběh záznamu i ovládání pohonu zůstávají stejné.

## Diagnostika otočení · pouze TEST

Vyžaduje aplikaci od 0.6.0 a firmware C3 0.4.0. Otevři Diagnostiku a Motor. Nejdřív ověř krátký test 20 impulzů. Delší pohyby používej jen
po ověření 3 200 impulzů na otáčku výstupní osy, volné dráhy v obou směrech,
vůle kabelů a dostupného vypínače pohonu. Od 0.7.0 potvrzení platí během stejné návštěvy
záložky Motor. Odchod, ztráta fokusu nebo odpojení USB ho ruší.
Před každým pohybem ověř volný prostor i kabely.

| Tlačítko | Povel | DIR | Impulzy STEP |
| --- | --- | --- | --- |
| Krátký test | JOG1 | LOW | 20 |
| ← 90° | JOG2 | HIGH | 800 |
| 90° → | JOG3 | LOW | 800 |
| ← 180° | JOG4 | HIGH | 1 600 |
| 180° → | JOG5 | LOW | 1 600 |

Drž vybrané tlačítko až do vypnutí pohonu. Prvních 1,5 s stojí.
Delší testy mají rampu od 20 do 6 ms mezi impulzy a zpět.
Při puštění, opuštění tlačítka nebo ztrátě popředí se přestane obnovovat
povel. Po výpadku platných povelů zasáhne časový limit 120 ms ve smyčce C3.
Po přerušení další stisk zadává celý nový relativní pohyb. Nepokračuje
od posledního impulzu. Neexistuje automatický návrat ani měření polohy.
Směr a velikost otočení jsou předpoklady, ověř je podle značky na sestavě.
Počet impulzů nenahrazuje enkodér.

## Záznam v telefonu (Android 9+)

Připoj XIAO přes USB, povol přístup a počkej na živý svislý řez S9.
Bez dat je na obrazovce výslovně označené demo. Vyber projekt, profil a název.
Začni profilem Jeden řez, který neotáčí základnou. V náhledu táhni jedním
prstem pro otočení, dvěma přibližuj. Diagnostika zůstává samostatně.

Profily 9°, 45° a 180° vyžadují po každém řezu ruční posun. Předem ověř volnou
dráhu, vypínač a nastavení driveru. Drž tlačítko do dokončení posunu (asi 2 s).
Po 1,5 s začíná pohyb. Puštění přeruší povel. Další řez se uloží až po
potvrzení 20 impulzů a deaktivace driveru, ustálení a souvislé otáčce S9.
STOP ukončí záznam a ruší povel. Stav driveru nepotvrzuje skutečný pohyb osy.
Úhel je odhad (3 200 impulzů na otáčku, 2,25° na posun, offset S9 +103°).
Geometrii sestavy zatím neověřilo měření na zařízení.

Záznamy jsou v interní složce aplikace files/scans. Každý dokončený řez
se zapisuje s CRC a synchronizací na disk. Po přerušení lze otevřít platnou
část v Záznamech. Export PLY je v metrech a obsahuje všechny uložené body.
Neúplný export má značku INCOMPLETE. Před odinstalací exportuj data.
Fotky, GPS ani synchronizace s HUB2 zatím nejsou součástí záznamu.

## Diagnostika

Vodováha v obou polohách vyhlazuje zrychlení s časovou konstantou 0,2 s.
Kružnice odpovídají 5°, 10° a 20°. Bublina se zastaví u okraje, číselné
hodnoty pokračují. Zelená značí celkovou odchylku do 1° včetně.

[Schéma zapojení](wiring.svg) · [Testovací APK a obraz pro XIAO C3](dist/)

Verze 0.1.0 zavedla diagnostiku, 0.1.1 přidala měření expozice a svislou
vodováhu. Od 0.2.0 lze data sledovat jako text nebo HEX. Verze 0.3.0
obsahuje 2D radar, přehled stavu desky a korekci expozice.

Lokální diagnostika pro Android 9+ bez účtu a internetového oprávnění.
Zobrazuje volné místo na svazku aplikace, vzorkovací frekvenci akcelerometru
a gyroskopu, náklon telefonu a jednorázovou
polohu z GPS. Údaj o náklonu vyžaduje klid a není kalibrací skeneru.
Výchozí poloha je na výšku s USB dole. Pro měření na stole polož
telefon displejem vzhůru a zvol Na stole. Aplikace si volbu pamatuje.

Fotoaparáty jsou ty, které systém nabízí aplikacím přes Camera2.
Maximální JPEG není rozlišení testovacího snímku. Pro kontrolu se vybere
menší rozlišení, pořízený JPEG a jeho čas zůstanou jen v paměti.
Před snímkem se zpracuje nejméně osm náhledových snímků. Čekání
na tři po sobě jdoucí potvrzení ustálené expozice končí nejpozději
po 30 snímcích i u zařízení, která stav expozice neposkytují.
Společná časová základna se senzory telefonu nezahrnuje čas ESP32.
Korekce −2 až +2 EV se zaokrouhluje podle možností objektivu.
Výsledek ukazuje nastavenou korekci a podíl vzorkovaných pixelů s R, G i B
alespoň 250. Světlé předměty mohou být bílé i se správnou expozicí.

## USB test

1. Připoj samotnou desku XIAO ESP32-C3 bez driveru, motoru a LiDARu
   k telefonu datovým kabelem. Telefon musí být USB hostitel.
2. Vyhledej Espressif 303A:1001. Tento identifikátor sdílí více typů ESP.
3. Povol USB a spusť živý terminál nebo třísekundový test příjmu. Pokud se po systémovém
   dialogu vrátí tlačítko bez výsledku, stiskni je znovu.
4. Aplikace čte CDC a při testu motoru zapisuje na CDC. Nemění DTR ani RTS,
   neprogramuje desku. Terminál drží posledních 4096 bajtů, HEX ukazuje
   posledních 256. Při odchodu z aplikace se čtení zastaví.
   Nulový příjem sám o sobě neznamená nefunkční desku.

## Příjem USB a diagnostika 0.4.2 TEST

Nejdřív aktualizuj aplikaci. Rozpozná pohon s firmwarem 0.3.0 i 0.3.1.
Starší aplikace povolují pohon pouze s 0.3.0. V terminálu sleduj údaj
„Telefon … chybí“ od prvního platného rámce při každém novém příjmu
nebo vyčištění. Ukazuje mezery mezi platnými pořadovými čísly S9,
nikoli ztráty před prvním nebo po posledním rámci. Duplicity a začátky
nových řad se počítají zvlášť. Číslo od startu desky zahrnuje i stavové
řádky a dobu bez čtení. Chyby před dekódováním na XIAO mají vlastní údaj.

Vykreslení radaru a formátování terminálu uvolňují zámek hned po kopii.
Firmware 0.3.1 žádá 16 KiB USB TX místo 4 KiB, z toho 384 B rezervuje
pro stav. Při nedostatku paměti zkusí 4 KiB. Dlouhý výpadek může dál
způsobit ztráty. Bez testu skutečné sestavy nelze potvrdit propustnost.

## RGB pro XIAO ESP32-C3 · TEST 0.4.0

Výchozí sestavení mini_c3 (ORBIS-C3-0.4.0.bin) nechává RGB vypnuté.
Volitelná varianta mini_c3_rgb (ORBIS-C3-0.4.0-RGB-GND.bin) je pouze
pro ověřenou čtyřvývodovou diodu se společnou katodou na GND.
Před použitím ověř pořadí pinů a proudové omezení každého kanálu zvlášť.
R D4 (GPIO6), G D5 (GPIO7), B D6 (GPIO21, TX může při startu blikat).
D4 a D5 pak neslouží pro I²C. [Pinout Seeed](https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/).

V Diagnostice po připojení USB zvol **Test RGB**.
Deska musí hlásit vypnutý pohon, připravenou RGB variantu a data S9.
Červená D4, zelená D5 a modrá D6 se vystřídají po 1,2 s. Aplikace
ukazuje kanál hlášený firmwarem, skutečnou barvu ověř pohledem.
Povel B0 (hex) je jednorázový. Zpráva RGB,0 znamená konec testu nebo
pohotovost, RGB,1 až RGB,3 označují testovaný kanál. Chyba nebo zahájení
skenování test ukončí. Při neúplném záznamu nejprve zvol Nový sken.

Od 0.6.0 aplikace podporuje stav přes USB s firmwarem 0.4.0.
Mimo povely pohonu posílá po 250 ms jeden bajt A0–A4 (hex).
Slabá bílá znamená pohotovost, modrý pulz záznam, zelená uložení v telefonu,
oranžová přerušení a červený dvojblik chybu zápisu nebo chybějící data S9.
Zelená nepotvrzuje odeslání na HUB. Připojení stavového kanálu krátce blikne
tyrkysově, po 3 s bez zprávy v pohotovosti následují dvě oranžová bliknutí.
Při ztrátě spojení během záznamu zůstává oranžová, pokud má deska napájení.
Chyba má přednost. Signalizace nepoužívá Wi-Fi.

## Firmware XIAO ESP32-C3 0.4.0 TEST

Krátký USB test A4988. Před programováním uložit původní flash
do soukromé zálohy, odpojit driver i periferie. Zapojovat bez napájení.
Obraz BIN spojuje bootloader, tabulku oddílů, boot_app0 a aplikaci
pro 4MB desku od adresy 0. Zápis přepíše i prostor mezi oddíly.
Používat pouze s odpovídající deskou. Při resetu musí mít EN externí
pull-up 10 kΩ na 3,3 V. D3 = EN, D1 (GPIO3) = DIR (LOW), D2 (GPIO4) = STEP.
Pozor, starší firmware 0.2.0 měl STEP a DIR opačně.
BOOT už motor neovládá. V klidu je EN vysoko.

Pro první test použij samostatný zdroj VMOT 12 V s proudovým omezením,
společnou zem, 100 µF / 25 V u VMOT a ověř nastavení proudu driveru.
VDD připoj na 3V3, RESET a SLEEP drž vysoko. Nepřepojuj pod napětím.
Zajisti volnou dráhu a dostupné vypnutí VMOT. V aplikaci stiskni
**Test motoru**, povol USB a počkej na stav pohonu. Pokud už běží živý
terminál, můžeš přejít přímo k přidržení tlačítka. Přidrž 1,5 s a dál
drž pro nejvýše 20 impulzů po 20 ms. Puštěním test ukončíš. Po vypnutí
driveru osa nedrží. Před dalším pokusem pusť tlačítko alespoň na 250 ms.

Pro krátký test při držení posílá aplikace řádky JOG1 přes USB CDC, nejdéle 2,2 s.
Povel STOP nebo 120 ms bez obnovy ruší pohon v běžící smyčce firmwaru.
Jde o softwarový limit, fyzické odpojení VMOT musí zůstat dostupné.
Terminál vypisuje FW,0.4.0,STEP,počet,EN_LOW,stav,JOG,režim. Počet impulzů
nepotvrzuje mechanický pohyb. Verze protokolu ORBIS zůstává 0.1.0.

Sestavení z adresáře orbis/mobile vyžaduje PlatformIO a soubor
hanzscan/include/scan_core.h ze stejného repozitáře.

```bash
pio run -d firmware
```

UART1 čte D7 (GPIO20) rychlostí 115200 Bd, 8N1. TX čidla musí mít
ověřenou úroveň 3,3 V, jinak je třeba vhodný převodník. USB CDC vysílá
řádky ASCII zakončené LF. Stav přichází jednou za sekundu i bez LiDARu.

- ORBIS,0.1.0,stav_UART,počet_bajtů,platné_rámce,vadné_rámce,zahozené_řádky
- S9,pořadí,čas_us,rychlost_Q6,úhel:mm,…  (8 dvojic oddělených čárkami)

V každé dvojici je úhel v setinách stupně a vzdálenost v celých mm.
Nula znamená chybějící odraz. Čas je 32bitový údaj micros() při dekódování
rámce. Graf zobrazuje rovinu čidla do 6 m v půlstupňových intervalech.
Není to půdorys při svislé montáži. Data starší než 950 ms mizí.

## Lokální sestavení

Vyžaduje Python 3, JDK 17, Android SDK Platform 35 a Build Tools 35.0.0.
Nastav JAVA_HOME a ANDROID_HOME na kořeny příslušných instalací.
Volitelné ORBIS_ANDROID_JAR a ORBIS_BUILD_TOOLS přepisují jejich cesty.
Testovací klíč patří mimo repozitář a není určen k publikaci.

```bash
export ORBIS_DEBUG_KEY="$HOME/orbis-local-test.jks"
python build.py
```

Výstup je build/Orbis-Scan.apk. Skript kontroluje podpis přes apksigner.
