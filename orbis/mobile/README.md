# Orbis Scan 0.4.1

Orbis Scan je nový název HanzScanu. Android aplikace dříve označená ORBIS Mini používá pro spojení s XIAO ESP32-C3 výhradně USB.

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

## Firmware XIAO ESP32-C3 0.3.0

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

Pouze při držení posílá aplikace řádky JOG1 přes USB CDC, nejdéle 2,2 s.
Povel STOP nebo 120 ms bez obnovy ruší pohon v běžící smyčce firmwaru.
Jde o softwarový limit, fyzické odpojení VMOT musí zůstat dostupné.
Terminál vypisuje FW,0.3.0,STEP,počet,EN_LOW,stav. Počet impulzů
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
