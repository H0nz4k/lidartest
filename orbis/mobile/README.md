# ORBIS Mini 0.2.0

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

## USB test

1. Připoj samotnou desku XIAO ESP32-C3 bez driveru, motoru a LiDARu
   k telefonu datovým kabelem. Telefon musí být USB hostitel.
2. Vyhledej Espressif 303A:1001. Tento identifikátor sdílí více typů ESP.
3. Povol USB a spusť živý terminál nebo třísekundový test příjmu. Pokud se po systémovém
   dialogu vrátí tlačítko bez výsledku, stiskni je znovu.
4. Aplikace čte pouze vstup CDC. Neposílá příkazy, nemění DTR ani RTS,
   neprogramuje desku a nerozlišuje obsah přijatých bajtů.
   Nulový příjem sám o sobě neznamená nefunkční desku.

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
