# ORBIS Mini 0.3.0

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
4. Aplikace čte pouze vstup CDC. Neposílá příkazy, nemění DTR ani RTS,
   neprogramuje desku. Terminál drží posledních 4096 bajtů, HEX ukazuje
   posledních 256. Při odchodu z aplikace se čtení zastaví.
   Nulový příjem sám o sobě neznamená nefunkční desku.

## Firmware XIAO ESP32-C3 0.1.0

Diagnostika bez řízení motoru. Před programováním uložit původní flash
do soukromé zálohy, odpojit driver i periferie. Zapojovat bez napájení.
Obraz BIN spojuje bootloader, tabulku oddílů, boot_app0 a aplikaci
pro 4MB desku od adresy 0. Zápis přepíše i prostor mezi oddíly.
Používat pouze s odpovídající deskou. Při resetu musí mít EN externí
pull-up na 3,3 V. Firmware drží D3 vysoko a D1, D2 nízko.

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

Výstup je build/ORBIS-Mini.apk. Skript kontroluje podpis přes apksigner.
