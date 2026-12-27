# Historie ORBIS

## 4.25.0 · 27. 12. 2026

- `98927befaa09ba9ded44351d4596ad1afc966fcf ORBIS-All-4.25.0.sh b915e335ba80164db474017afb08e2b519009668fe42f14d24489903020ac5cd`
- Skener a API 4.25.0, zdroj b430abc5b393e1f53fd5fc74631f2e645827cdbf, panel 1.3.2, aktualizátor 1.1.0, zpracování MSI a dashboard beze změny. Režim ORBIS_SCANNER_ONLY vyžaduje Git Bash, SSH a oprávnění k restartu skeneru. Soubory skeneru jsou přímo v balíčku s kontrolními součty.
- Plynulý sken zapisuje CSV a metadata při pohybu v samostatném procesu spawn. Nativní řízení C reaguje na dobu zápisu už při jediné dávce. Od 250 ms cíl nejvýše 70 %, od 650 ms 40 %, návrat po sekundě klidu. Časovač 1 s a STOP zachovány. Měří se i poslední mezera včetně ukončení a CPU čas řídicího vlákna při nejdelším poll a guard.
- Instalace ze stavu error je povolena jen po konkrétním STEP GPIO23 timeoutu s ukončeným během, stavem skenu error, bez zpracování a HOLD, s ověřeným GPIO a podporou točny. Po restartu vždy vyžadován zdravý stav.
- Ověření v simulaci bez GPIO · test_rpi_scan_server 25, test_adaptive 6, test_turntable 11, test_v12 5, test_long_scan 2. Zpoždění zápisu 1,24 s, zpomalení a návrat, STOP, výpadek řízení. Samostatný test_storage_stress.py ověřil pořadí a počty 2 200 000 syntetických řádků v 80 skupinách. Ověřen přechod z 4.4.1 pro oba spouštěče, blokace aktivního skenu, rollback při chybě instalace, opakování a kontrola restartu s náhradami služeb.
- Publikováno na GitHubu, balíček stažen a porovnán. Na skutečném RPi zatím nenasazeno. Časová souvislost se zápisem není důkaz příčiny. Při skutečné ztrátě řízení se motor nadále zastaví.

## 4.24.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `1c4a9671dfb63a3018df5cad8c528391b65f1fa3 ORBIS-All-4.24.0.sh 4e15a8064909df0e633cb973a702271e2589c45f5573c5bf5e64a79335c6fdb3`
- Aktualizátor 1.1.0, pomocník HUB2 1.18.0, MSI Compute s CUDA, SSH. Přidán import jednotlivého přerušeného skenu podle ID a přepínání zpracované verze a originálu v archivu. [Návod](NAVOD-4.24.0.md).
- Kontrola zdroje, počtu bodů a SHA-256. Atomické uložení do .orbis-partials na HUB2, původní stav zachován. Bez obnovy motoru, bez zarovnání průjezdů a bez automatického zařazení všech chyb.
- Ověřeno v simulaci včetně chyb instalace, návratu, opakování a neúplných přenosů. CPU test 2 006 213 bodů, lokální HTTP a Chromium včetně změny zdroje. Testovací data, skutečný skener, Windows CUDA a nasazení v domácí síti neověřeny na zařízení.
- Publikace na GitHub. Test test-partial-4.24.0.py patří vedle balíčku.

## Doplněk pro výsledky 1.0.0 · 27. 12. 2026

- `45af2db32300153da12e37de0427cad617280090 setup-results-1.0.0.sh ea8696c0b7f9ffebc03b23cf35b0f5d87f5cf5f1d429fc0fdbc7854aeffaf599`
- Pro ORBIS 4.23.0 na HUB2, kde je ProtectHome=yes. Samostatný doplněk přes Git Bash, SSH a sudo. Příkaz `bash setup-results-1.0.0.sh hanz@HUB2.local` nastaví pouze pro dashboard připojení složky výsledků Compute jen ke čtení pod /run a COMPUTE_HOME. Restartuje dashboard a kontroluje bod připojení, identitu složky, oprávnění ro a proměnnou v běžícím procesu. Při chybě obnoví konfiguraci. Odebrání stejným příkazem s argumentem remove. Beze změny aktualizátoru, MSI a skeneru.
- Ověřen veřejný soubor, syntaxe Bash a systemd-analyze verify, simulace instalace, opakování, odstranění a návratu po chybě. Skutečné připojení a zobrazení na HUB2 zbývá ověřit.

## 4.23.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `1a7c1a8e157b8d00d839300392e7038f6213c7b1 ORBIS-All-4.23.0.sh 3b6cb5060cd440d365face415e99acef075e5e28fd4e9fbbc2e179edfcdc5ac5`
- HUB2 · sjednocený pohled v archivu, volba originálu i zpracování z obou zdrojů, čtení binárního detailu po blocích pod kontrolou oprávnění, použití ve skládání. Originály a archivní výpočty se nepřemisťují. Pouze validní páry reportu a detailu pro existující originál. Aktualizace jen HUB2 přes ORBIS_HUB_ONLY=1, kontrolní výpis dostupnosti, správce 1.17.0. Vyžaduje SSH klíč, jednorázové schválení správce, přístup dashboardu k adresářům a WebGL2. Aktualizátor 1.1.0, formát výsledků 4.22, panel 1.3.2 a API 4.7.1 zachovány.
- Ověřeno stažení po bajtech, opakování a obnova dashboardu po chybě, odmítnutí nepovoleného požadavku, nesprávného ID a odkazů, neúplných výsledků a neplatného manifestu. Chromium v izolaci s reálným výsledkem Compute (396 442 bodů), přepnutím na 628 254 původních bodů a druhým detailem (214 692 bodů) včetně načtení obou vrstev. Simulace úspěchu i chyby v režimu pouze HUB2 bez komunikace se skenerem a regrese celé instalace včetně blokace při skenování. Test v test-results-4.23.0.py.
- Publikováno pro instalaci. Fyzický HUB2 a přístup služby do domovského adresáře dosud neověřeny. Sítě, normály a RGB z výsledků nejsou importovány jako samostatné vrstvy, Studio vykresluje geometrii bodů. Žádné privátní skeny v repozitáři.

## 4.22.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `0055f92fa5366fa33e200b764e998701d71b7631 ORBIS-All-4.22.0.sh 26544c5af56799f43ce88583d089e6c3d7fbddcbc943392e12d306787414c519`
- MSI a HUB2 · automatický přenos celého originálu přes SSH, priorita ORBIS_FIRST_SCAN, kontrola počtů a SHA-256, 5mm centroidy a síť na CUDA, tři pohledy v PNG a report zařízení. Oddělená fronta od interaktivního CLIP. Zámek, dočasný adresář a potvrzení zápisu. Zdroj full422.py a test-full-4.22.0.py ve složce aktualizací.
- Požadavky · Compute s PyTorch CUDA, SSH klíč a zápis do archivu. Aktualizátor 1.1.0, Studio 4.21.0, panel 1.3.2 a API 4.7.1 zachovány. Instalátor restartuje skener v klidu.
- Ověřeno stažení balíčku po bajtech, syntaxe, izolovaná simulace instalace i opakování, blokace skenu, chyba SSH, obnova souborů a blokace pozdního restartu. Dva lokální procesy přes roury na Linuxu s CPU ověřily přenos i výpočet nad vzorkem 240 472 bodů a opakovanými daty jiného interiéru o 6 506 158 bodech. Přerušení, částečný sken, opakování, kontrola počtu a rotace. Žádné soukromé skeny v repozitáři.
- Publikováno pro instalaci. Fyzický HUB2, Windows MSI, RTX a celý cílový originál v tomto prostředí nedostupné. Výsledky jsou přístupné jako soubory. Test CPU neověřuje výkon CUDA.

## 4.21.1 · 27. 12. 2026

- Commit, balíček a SHA-256 · `974674581a6ac9f3911b856415d1795c43a0c724 ORBIS-All-4.21.1.sh 9eef35491dc7671f258591e419f9d5c8b7426a5f230fe01e01322459cbbb172c`
- RPi, panel 1.3.2 a API 4.7.1. Stisk nebo otočení enkodéru v klidu zapne HOLD na 60 sekund od posledního vstupu. Sken přebírá pohon bez přerušení ENABLE. Po skenu a při startu systému je HOLD vypnutý. Během přípravy restartu server blokuje i nový požadavek na držení.
- Aktualizátor 1.1.0, HUB2 a MSI beze změny. Bez nových závislostí. Vyžaduje klid skeneru a restart RPi. Kontrola po restartu vyžaduje podporu časovaného HOLD a připravené GPIO.
- Veřejný balíček ověřen po bajtech. Izolovaná simulace části RPi ověřila přechod z 4.21.0, opakování, blokaci při skenu, obnovu ze zálohy po chybě zápisu a kontrolu stavu. Na fyzických zařízeních neinstalováno ani neověřeno.

## 4.21.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `d768776c758964b3b173421ec165b922ca6f4bcb ORBIS-All-4.21.0.sh aa89b68ed12653128d7e330c0154e40b32a23e93ffe8281ff797af3220775df2`
- ORBIS 3D Studio. Lokální cíle podél volných hran, ověření paprsků proti síti, půdorys a doporučení profilu podle odstupu. Zdroje planner-4.21.0.js a planner-ui-4.21.0.js. Regrese přes node test-planner-4.21.0.cjs.
- Čtyři výřezy ze tří venkovních skenů, sítě 30 mm bez doplnění. První oblast kmene ze dvou skenů dala 285° kolem cíle při 2,2 m, 10 z 12 paprsků bez zákrytu sítí. Strom, 18 otáček, HD 75 a Outdoor 10 mm. Další návrhy 270° a 255° míří na jiné oblasti. Odhad závisí na výběru a chybějících datech. Nové měření ani ověření v terénu neproběhlo.
- Testy předvoleb, mezí, zakrytí a prázdné hranice, Chromium při 390 px, změna oblasti i odstupu a exporty. Stažený veřejný balíček shodný po bajtech. Simulace úspěchu, opakování, blokace skenem, selhání SSH, obnovy zálohy i restartu RPi.
- Bez nových závislostí. HUB2 1.16.0 s jednorázovým schválením, API RPi 4.7.0 a panel 1.3.1 beze změny. Fyzicky nenasazeno. [TODO](TODO-4.21.0.md).

## Panel 1.3.2 · 27. 12. 2026 · zdrojová změna

- Panel a generovaný server RPi zapnou HOLD na 60 sekund od posledního stisku nebo otočení enkodéru. Po startu systému je motor volný. Sken přebírá pohon bez přerušení ENABLE a po dokončení ho uvolní. STOP ruší držení okamžitě.
- Vyžaduje současnou aktualizaci panelu a serveru s podporou HOLD. Bez nových závislostí. Ověřeno na Linuxu se simulovanými GPIO včetně časovače, předání pohonu, STOP a výpadku řízení.
- Bez fyzického ověření a nasazení na RPi. Vydaný balíček a latest.txt zůstávají beze změny.

## 4.20.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `9bf36ff4231eba3a9582e53c042f9ac422e59003 ORBIS-All-4.20.0.sh 2f5f5f82a0cd9509cf47646a1b249d1379d46d2ea969184b77c364fba3f02e6a`
- Studio vytváří 3D síť výřezu z lokálního pole vzdáleností s orientovanými normálami. Volitelné vyhlazení a doplnění malých otvorů, otočný náhled, volné hrany, OBJ a STL. Zdroje mesh-4.20.0.js, mesh-view-4.20.0.js a mesh-ui-4.20.0.js. Regrese přes node test-mesh-4.20.0.cjs.
- Tři venkovní skeny, čtyři výřezy a kroky 20, 30, 40 a 60 mm. Kmen z 4.19 se 29 158 body při kroku 30 mm dal 7 884 vrcholů, 13 771 trojúhelníků a 2 039 volných hran. Oprava 8 smyček přidala 36 trojúhelníků. Medián vzdálenosti těžiště původních trojúhelníků k nejbližšímu vstupnímu bodu 11,1 mm, 95. percentil 23,2 mm. Nejde o nezávislou přesnost. Zadní strana a pásy bez podkladů zůstaly otevřené. Tenké prvky mohou splývat. Bez záruky tisknutelnosti.
- Ověřeny oddělené roviny, kulová plocha, odmítnutí přímky, orientace společných hran a exporty. Chromium s širším výřezem kmene na šířce 390 px, náhled i přepnutí opravy. Porovnány souřadnice trojúhelníků OBJ a STL po převodu jednotek. Veřejný balíček porovnán po bajtech. Izolovaně simulována instalace i opakování, blokace skenem, výpadek SSH, obnova záloh a restart RPi.
- Bez nových závislostí. HUB2 1.15.0 s jednorázovým schválením, API RPi 4.7.0 a panel 1.3.1 beze změny. Fyzicky nenasazeno. [TODO](TODO-4.20.0.md).

## 4.19.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `82401f10ad3bdc5feadbc7a3a6eb763f40245c49 ORBIS-All-4.19.0.sh 563ac9cb0bab15225889e0f6d508c333a5d27d640d2eb7369b75b450204a01ff`
- Studio skládá souvislé části podle vzdálenosti středů buněk a počtu kontaktů na hranici. Kontakt doložený více skeny snižuje potřebný počet spojů. Vratná maska, pohledy XY a XZ, počty společných buněk a návrh dalšího směru. Zdroje coverage-4.19.0.js a coverage-ui-4.19.0.js. Spuštění regrese přes node test-coverage-4.19.0.cjs.
- Tři venkovní skeny. Po výběru profilu kmene ze dvou stanovišť se spojilo 9 částí do 29 158 bodů. Společných 655 z 6 421 obsazených buněk při hraně 40 mm. Širší výřez dal 43 756 bodů a 1 578 z 10 397 buněk. Další tři jednopohledové výřezy bez průkazu překryvu. Blízké osy se slily při kroku 15 i 20 mm. Bez ověření úplnosti a správnosti hranic. Doporučený směr neřeší překážky.
- Testy pokryly spoj, oddělené skupiny, podložku, neplatná data a úhly. Chromium ověřil zrušení, převzetí, uložení a obnovu dvou vrstev, shodu XYZ exportu širšího výřezu i šířku 390 px. Ověřena shoda veřejného balíčku po bajtech. Izolovaně simulována instalace, opakování, selhání a obnova ze zálohy i restart RPi.
- Bez nových závislostí. HUB2 1.14.0 s jednorázovým schválením, API RPi 4.7.0 a panel 1.3.1 beze změny. Fyzicky nenasazeno. [TODO](TODO-4.19.0.md).

## 4.18.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `feecde5dd6ff618872d4d2ad9f6350276cb38746 ORBIS-All-4.18.0.sh 66815f8c0c20cd06b6d12398424560bf2448493faaae1e190f1d9c894d29be84`
- Studio přidává výběr proměnlivého kmene, válce X/Y/Z, zakřiveného povrchu a tenkých přímých prvků. Samostatné zdroje profiles-4.18.0.js a profiles-ui-4.18.0.js. Regrese přes node test-profiles-4.18.0.cjs včetně syntetických válců, krátkých oblouků, roviny a šikmých prutů.
- Pět ručních výřezů ze tří venkovních skenů, krok 20 mm. Dva samostatné pohledy na kmen daly 13 435 / 19 188 a 16 126 / 25 572 bodů ve 12 řezech. Mediány průměrů 101 a 108 cm bez fyzické kontroly. Pevný válec oba odmítl. Hlavní plynulá plocha obsahovala 17 465 a 22 777 bodů. Tenké prvky měly 205 + 137 / 464, 130 / 386 a 347 / 3 032 bodů. Poslední osa má slabou podporu. Výsledky vyjadřují velikost výběru, přesnost bez ručních masek neznáme.
- Chromium ověřil obnovu masky a shodu exportu 13 435 bodů, také rozložení při šířce 390 px. Veřejný balíček stažen a porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky beze změny, jednorázové schválení programu HUB2 1.13.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních. [TODO](TODO-4.18.0.md).

## 4.17.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `a74e6de386c2930df2aed03c096c147a067401b8 ORBIS-All-4.17.0.sh 600a1c1e293a37852e90e2e77536272307b4bec66560d3ecd45927b1211ed65d`
- HUB2, 3D Studio → Složit skeny → Upravit výběr. Kliknutí na geometrickou část nebo plochu, štětec, laso, nahrazení, přidání, odebrání, až 24 kroků historie v editoru, zrušení a převzetí. Výběr pro viditelné výřezy, volitelné skrytí pohledů pod 80 body. Uložení konečných masek a export bez změny archivu.
- Štětec a laso používají projekci všech bodů, hloubku po blocích 3 × 3 pixelů od nejbližšího povrchu, 5 mm, 2 cm, 5 cm nebo průchozí režim. U otvorů může být zasaženo vzdálené pozadí. Kliknutí bere celou vypočtenou skupinu, identita fyzického předmětu není zaručena. Limity a postup v README.
- Čtyři reálné skeny. V Chromiu na výřezu desky ze tří stanovišť po čištění a rozdělení kliknutí vybralo 21 437 bodů, zkušební tah štětcem odebral 883, laso dalších 1 168. Zpět, znovu, přidání, zrušení, uložení a obnova. Všech 19 386 XYZ v exportu odpovídá uloženým maskám v toleranci 0,51 mikrometru zaokrouhlení. Šířka 390 px bez přetečení. Samostatný kruhový test stejné oblasti s hloubkou 2 cm proti průchozímu režimu na svislých plochách 17 897 proti 61 520 a na kmenu 5 779 proti 8 641 bodům. Jde o kontrolu nástrojů bez ručních anotací. Soukromá data mimo Git.
- Zdroje selection-4.17.0.js a selection-ui-4.17.0.js. Node test-selection-4.17.0.cjs ověřuje překryté vrstvy, směry kamery, operace s výběrem a minutí. Ověření na telefonu a další testy uvedeny v [TODO](TODO-4.17.0.md).
- Veřejný balíček stažen a porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky beze změny, jednorázové schválení programu HUB2 1.12.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních.

## 4.16.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `a1aa056cb8331aa7657aa721d4470ee296ca1a34 ORBIS-All-4.16.0.sh 38961d3306ea2b4bba625b4341cd451f3324fac8d6af87f95d554ebc1b2998b9`
- HUB2, 3D Studio → Složit skeny → Povrchy a hrany. Výpočet ve Web Workeru, normály z lokální kovariance, růst ploch s kontrolou úhlů a vzdáleností, pásmo u styku a souvislé skupiny na obou stranách první plochy. Až 12 ploch a 12 skupin. Výchozí buňka 20 mm. Při podílu první plochy pod 10 % se návrh v rozhraní odmítne. Náhled, obrácení výběru, složení s předchozí maskou, uložení a export. Archiv beze změny.
- Čtyři reálné skeny po čištění 4.15.0. Deska při 20 mm z 347 221 bodů zahrnuje hlavní plochu 195 113 bodů se sklonem 3°, dvě skupiny nad ní 21 437 a 41 558 bodů a dalších 89 113 bodů. U svislých ploch při 15 mm návrhy 41 919 a 32 418 bodů (89° a 90°). U kmene při 30 mm první plocha jen 827 z 18 542 bodů. Skupiny nejsou ověřené fyzické objekty. Soukromá data mimo Git.
- Zdroje surfaces-4.16.0.js a surfaces-ui-4.16.0.js. Node test-surfaces-4.16.0.cjs ověřuje dva kontakty s podložkou, nakloněnou rovinu, degenerované případy, opakovatelnost a masky. Chromium s reálnými zarovnanými výřezy, zrušení, převzetí, uložení a obnova. Všech 21 437 XYZ souhlasí po zaokrouhlení. Objekt PLY 2 144 buněk při 20 mm. Šířka 390 px bez přetečení.
- Veřejný balíček stažen a porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky beze změny, jednorázové schválení programu HUB2 1.11.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních. [TODO](TODO-4.16.0.md).

## 4.15.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `9b2ece8b89900902173594d315a23ee9634e1547 ORBIS-All-4.15.0.sh c88d5ac6294a5d26dc6013789cbacd6c30f1dc70949b02756fdc2c444e21d7e4`
- HUB2, 3D Studio → Složit skeny → Odstranění okolí. Výpočet ve Web Workeru, vratná maska pro každou vrstvu, barevná kontrola, původní pořadí souřadnic, uložení masky s kontrolou vstupních bodů a oba exporty. Původní soubory v archivu se nemění.
- Mřížka 15, 20 nebo 30 mm. Hlavní souvislá oblast podle hlasů jednotlivých stanovišť se zvýhodněním první viditelné vrstvy. Při více vrstvách vyžaduje jádro podporu dalšího pohledu v okolí, okraj do dvou kroků může pocházet z jediného pohledu. Odmítnutí podobně velkých skupin, nedostatečného jádra a ztráty více než 65 % v kterékoli vrstvě. Limity 3 miliony bodů a 400 tisíc buněk. Geometrie sama nezaručuje identitu předmětu ani oddělení dotýkajících se ploch.
- Čtyři skutečné skeny, výřezy ze 4.14.0. Svislé plochy ze tří stanovišť při 15 mm 231 014 → 173 988, oblast desky 350 177 → 347 221. Při 20 mm zůstala u svislých ploch připojena sousední plocha. Samostatný kmen při 15 mm ztrácel i horní část (8 852 z 19 188), proto Auto pro jeden pohled 30 mm (18 542 ponecháno). Kmen se neslučoval s nejednoznačným druhým pohledem. Bez ručních anotací nelze vyčíslit přesnost odstranění okolí. Soukromá data mimo Git.
- Zdroje cleanup-4.15.0.js a cleanup-ui-4.15.0.js. Node test-cleanup-4.15.0.cjs ověřuje okraje z jediného pohledu, oddělenou skupinu, nezměněný vstup, doplněk masky, opakovatelnost i odmítnutí nejasného vstupu. Chromium s reálnými zarovnanými výřezy, vrácení bodů, obnova uložených masek, všech 173 988 exportovaných XYZ souhlasí po zaokrouhlení. Objekt PLY 10 102 buněk při 20 mm. Ověřena šířka 390 px.
- Veřejný balíček stažen a porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky beze změny, jednorázové schválení programu HUB2 1.10.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních.

## 4.14.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `c8f938504a0cf096ac8d7845e42ed98b1f30efa5 ORBIS-All-4.14.0.sh 51ebcf3830f73b31cbc6a07043df5c6bece1ff8d091ce369c96abae215899190`
- HUB2, 3D Studio → Složit skeny → Jeden objekt → Najít v dalších skenech. Výběr pouze v pevné vrstvě, sekvenční hledání ve viditelných dalších skenech ve Web Workeru, volba stávajících poloh, náhled před převzetím. Stávající archiv se nemění.
- Zarovnání celých scén, 729 počátečních posunů v okolí, nejvýše šest lokálních optimalizací včetně nulové polohy. Rotace zůstává uzamčena. Limit posunu 35 cm. Hodnocení v obou směrech na vzorcích do 12 000 bodů po zředění mřížkou 20 mm. Brána 40 mm, minimální překryv 32 %, minimální skóre s váhou podle vzdálenosti 0,16. Pod 60 % překryvu nebo skóre 0,35 označení nejistoty. Při další poloze vzdálené přes 12 cm se skóre alespoň 94 % nejlepšího odmítnutí návrhu.
- Šest skutečných skenů v původních osách, sedm porovnání bez zadání cílového výřezu. Oblast desky 279 984 bodů → návrhy 6 203 a 63 990 bodů (81 a 89 %). Svislé plochy 163 801 → 8 877 a 58 336 (88 a 78 %). Kmen 19 188 bodů odmítnut kvůli dvěma podobným polohám asi 15 cm od sebe. Další dvě porovnání skončila při slabé shodě celých scén (7 a 25 % do 5 cm). Bez anotací nelze určit přesnost rozpoznání. Návrhy mohou zahrnovat okolí. Soukromá data mimo Git.
- Zdroje search-4.14.0.js a search-ui-4.14.0.js. Node test-search-4.14.0.cjs ověřuje zdroje, posunutý předmět, neměnnost vstupu, malý výřez, nepřítomný vzor a dva stejné objekty. Chromium s reálným PLY a uměle transformovaným vzorkem, oprava opakovaného otevření po návratu z náhledu, převzetí, uložení a obnova, ICP, export 83 614 bodů, šířka 390 px.
- Veřejný balíček porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky beze změny, jednorázové schválení programu HUB2 1.9.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních.

## 4.13.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `a66bc6cef443d7639acdee33b0d0630a8e84baa9 ORBIS-All-4.13.0.sh ab1c77ce39e77e0d653218b85edd57a2ac0926ca9b6500a231561c31ff00330c`
- HUB2, 3D Studio → Složit skeny → Jeden objekt. Výřez půdorysem a výškou pro viditelné vrstvy, uložení s polohou výběru, samostatné ořezy, volitelný zámek rotace při ICP. Sloučení s rovnou vahou stanovišť v každé buňce. ASCII PLY ukládá počet pohledů v poli stations. Výpočty registrace a fúze probíhají v prohlížeči. Archiv zůstává beze změn.
- Pět skutečných skenů, ruční volba oblastí, automatické zarovnání celé scény a lokální ICP jen posunem vůči prvnímu pohledu, mřížka 20 mm. Venkovní kmen ze dvou skenů 19 188 + 25 572 bodů → 28 159 buněk, 1 857 společných. Medián vzdálenosti všech bodů B k nejbližšímu bodu A 52,1 → 39,3 mm. Podíl do 30 mm 24 → 41 %. Volné ICP otočilo výřez přibližně o dalších 29°, proto je ve výřezu výchozí zámek rotace. V kanceláři tři skeny v původních osách, oblast desky 347 064 → 10 172 buněk (4 225 společných), svislé plochy 227 442 → 18 367 (7 673 společných). Výběry mohou zahrnovat i okolí. Bez nezávislé reference, symetrické a měnící se objekty vyžadují kontrolu. Data mimo Git.
- Zdroje fusion-4.13.0.js a fusion-ui-4.13.0.js. Node test-fusion-4.13.0.cjs ověřuje zdroje, ořez, váhy, překryv, odmítnutí vzdálené vrstvy a zámek rotace. Chromium s reálným PLY a uměle transformovaným vzorkem, výběr, uložení, obnova, ICP, export 82 567 bodů, šířka 390 px.
- Veřejný balíček porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky beze změny, jednorázové schválení programu HUB2 1.8.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních.

## 4.12.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `b84b6657d7547635431703ba4ddc742729c452d2 ORBIS-All-4.12.0.sh f3204611aca73967885e0016316da05ae7ff8df6ffe9c6ed2eece2acd17ea073`
- HUB2, 3D Studio, Objekty → Sestavy. Výběr navazujících částí svislého válce, vodorovných dílů, podpěr a možného opěradla. Nejvýše 24 výchozích částí, 4 096 bodů na díl, sousedství 6 cm, více kontaktních buněk, nejkratší nalezená vzdálenost do 45 mm. Přímé napojení na výchozí díl bez řetězení. Omezení příliš širokého opěradla upraveno po testu na syntetické židli. Pro hypotézu židle vyžadován i rozestup spodních prvků nad 21 cm a rozdíl jejich dolních konců pod 9 cm.
- Ruční úprava až osmi skupin, přiblížení, měření, PLY a odeslání celé sestavy k posouzení MSI. Původní skupiny zůstávají. Jeden vlastní dočasný výběr, bez automatického uložení do archivu. Kontaktní buňky ani minimální vzdálenost nedokazují fyzický spoj.
- Šest skutečných skenů, 2 008 996 bodů, automatické oddělení s buňkou 5 cm, filtr vypnutý. Shoda bodových štítků i návrhů tvarů s 4.11.0. Pět hypotéz ze 16 dílů ve třech skenech. Počty bodů 19 076, 52 109, 8 005, 2 828 a 1 270. Ve zbývajících třech skenech žádná sestava. Při posouzení celků stávajícím workerem na CPU geometrie označila jednu vodorovnou desku, čtyři neurčené výsledky. CLIP nepotvrdil židli. Bez ručních anotací nelze vyčíslit přesnost ani úplnost. Soukromé skeny a vizualizace mimo Git.
- Zdroje `assemblies-4.12.0.js` a `assembly-ui-4.12.0.js`. Test `node test-assemblies-4.12.0.cjs` ověřuje zdroje v archivu, otočenou židli, příliš blízké podpěry, chybějící spoj, zachování štítků a prázdný vstup. Chromium se skutečným PLY, simulovaná fronta pro vzorek 3 072 bodů, přesná shoda všech 8 005 souřadnic XYZ v exportu, odebrání a vrácení dílu, návrat na scénu a šířka 390 px.
- Veřejný balíček stažen a porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnova zálohy a simulace restartu RPi. Požadavky na instalaci beze změny, jednorázové schválení programu HUB2 1.7.0. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních.

## 4.11.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `5952e76d7ade1ba74779f4f450269194beba072a ORBIS-All-4.11.0.sh 9c6845e7b92e3aebfe6bc65facb5403f9352e6710c73c77ce90107c726db13d7`
- HUB2, 3D Studio, Objekty → Tvary 3D. Lokální analýza bodů XYZ s osou Z nahoru. Odhad hlavních směrů v XY, robustní rozměry, obsazení mřížky, průběh ve výšce a kruhové oblouky v devíti řezech. Nevyžaduje inference na MSI. Dosavadní CLIP zůstává samostatný. Analýza nemění původní skupiny, souřadnice ani export.
- Ověření na šesti reálných skenech s celkem 2 008 996 body, automatické oddělení, buňka 5 cm, bez filtru. Stejné přiřazení bodů jako ve 4.10.0. Ze 699 skupin mělo 384 alespoň 180 bodů. Po vyloučení 35 skupin označených jako zem, strop nebo stěna zbývá 349. Před kontrolou dělením vzorku 16 návrhů, po ní 13 (1 kmen či sloup, 5 vodorovných útvarů, 2 svislé panely, 5 úzkých svislých prvků). Počty podle skenů 5, 4, 4, 0, 0, 0. Bez anotací nelze vyčíslit přesnost. Předchozích 72 vzorků pro CLIP je jiný výběr. Soukromé skeny a vizualizace mimo Git.
- Zdroj `shapes-4.11.0.js` a test `node test-shapes-4.11.0.cjs`. Shoda kódu s archivem, otočené a posunuté tvary, odmítnutí podlahy, čáry i degenerace, neměnnost bodů. Chromium se skutečným PLY, výběr panelu a vodorovného útvaru, návrat na všechny skupiny a šířka 390 px. Veřejný balíček stažen a porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH, obnovení zálohy i simulace restartu RPi.
- Požadavky na instalaci beze změny, jednorázové schválení programu HUB2 1.6.0. Skener API 4.7.0 a panel 1.3.1 beze změny. Bez instalace na fyzických zařízeních.

## 4.10.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `b4cd16270a5af8d464da37d07ca63eaa1da9da04 ORBIS-All-4.10.0.sh 0ca5cfd3391c43908ee5707d79b0558ba27ce1b9e9b9d9b52fb87b44dda13cb5`
- Studio HUB2, automatické oddělení. Drobné zbytky 2–7 buněk lze vrátit k jedné skupině při více blízkých diagonálních kontaktech bez konfliktu s plochou či jinou skupinou. Bez řetězení a bez slučování dvou velkých objektů. Priorita i pro kompaktní ploché desky. Návrhy z MSI lze rovnou otevřít tlačítkem.
- MSI. Kontrola zakřivení porovnává vnitřní a vnější pětinu řezu. Pro návrh možného kmene je potřeba geometrická shoda a kmen nebo strom mezi dvěma nejlepšími konkrétními třídami CLIP. Postava vyžaduje aspoň pět hlasů ze šesti a dosavadní limity velikosti a skóre. Filtrování nepravděpodobných alternativ.
- Šest reálných skenů, 2 008 996 bodů, bez odšumění, automatické dělení 5 cm. Zbytek 132 552 → 131 665. V každé verzi výběr až 12 skupin na sken, celkem 72, do 3 072 bodů na skupinu, šest projekcí, CLIP ViT-B/32 na CPU. V 4.9.0 jeden návrh postavy (4/6), v 4.10.0 tento návrh neprošel. Dva nové návrhy zahrnují možný kmen (8/9 řezů a CLIP) a vodorovnou desku (geometrie). 70 skupin neurčeno. Výběr se změnil zařazením desky. Nejde o měření přesnosti, chybí referenční anotace. Soukromá data a odvozené náhledy mimo Git.
- Zdroje `worker-4.10.0.py` a `fragments-4.10.0.js`. Test `node test-objects-4.10.0.cjs` vyžaduje Python 3, NumPy a tar. Obsah balíčku, jednoznačná i sporná příslušnost, válec, rovina a deska. Ověřena shoda bodů pro model se vzorkovačem Studia u všech 72 skupin. Chromium se skutečným PLY a přehráním výsledku CPU přes simulaci fronty, výběr desky tlačítkem. Ověření veřejného balíčku, izolovaná instalace a opakování, blokace skenem, selhání SSH, rollback a kontrola simulovaného restartu.
- Nasazení vyžaduje funkční Compute s CUDA, SSH a jednorázové schválení programu HUB2 1.5.0. Panel 1.3.1 a API skeneru 4.7.0 beze změny. Fyzické stroje a živá fronta nebyly testovány ani aktualizovány.

## 4.9.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `401046899aafdc22d15bcb2b9df889d74c321b50 ORBIS-All-4.9.0.sh da98f36a6507d7cee417603e297d25c9ffabb2ecbcbaeb1a5dfe356051ecaecf`
- HUB2, 3D Studio. Volitelný filtr sousedů s kontrolou vyřazených bodů, jemnější síť a doplnění jednotlivých děr, dělení skupin přes úzké spoje. Při zobrazení celého čistého skenu se segmentace počítá před maskováním. Při opačném pořadí se u venkovního skenu změnil odhad rovin a největší skupina narostla z 95 693 na 218 825 bodů. Výřezy se počítají samostatně.
- Porovnání 4.8.0 → 4.9.0 na šesti reálných skenech s 2 008 996 body, bez filtru, 420 × 210, hrana 12 cm, skok 4 cm, buňka 5 cm. Trojúhelníků 367 255 → 369 418. Trojúhelníků s výškou pod 5 % nejdelší hrany 2 692 → 0. Zbytek mimo pojmenované skupiny 140 890 → 132 552 bodů. Automatika rozdělila 57 vstupních skupin před omezením počtu výstupů. Dva venkovní skeny 100 → 186 a 100 → 200 běžných skupin. Část rozdílu způsobuje zvýšení limitu. Bez ručních anotací nelze určit přesnost. Jemný filtr samostatně vyřadil 28 261 bodů, včetně možných detailů.
- Zdroj doplňkových funkcí `geometry-4.9.0.js`, test obsahu balíčku `node test-geometry-4.9.0.cjs`. Kontrola izolovaných bodů, zachování vstupu, mezery a hrany, rozdělení spojnice a úplnosti skupin. Chromium se skutečným skenem, přepnutí vyřazených bodů, obě sítě, výběr skupiny a PLY. Na šířce 390 px oba stupně filtru a návrat přes Bez filtru na původní počet bodů. Soukromé skeny zůstaly mimo Git.
- Stažený balíček porovnán po bajtech. Izolovaně ověřena instalace i opakování, blokace skenem, chyby SSH a služby, obnova zálohy, simulovaný restart a kontrola RPi. Vyžaduje WebGL2 a stávající prostředí MSI, HUB2 a skeneru. Instalační program HUB2 1.4.0 vyžaduje jednorázové schválení. API skeneru 4.7.0 a panel 1.3.1 beze změny. Bez instalace na živé stroje.

## 4.8.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `edb994c03e252f8e5c687b345380918724618e6a ORBIS-All-4.8.0.sh 50959bcc79e1f988d883cc8223abab09e3dddaa86fe63a9f3d11b5cd0ecb5e4d`
- HUB2, 3D Studio, Korekce osy. Rozlišení protilehlých paprsků podle úhlu a pořadí bodů, odhad bočního posunu ve workeru, ruční rozsah ±150 mm, náhled před a po se stejnou kamerou, volitelné barvy směrů, místní uložení pro daná data a samostatný export PLY. Originál a nastavení pohonu zůstávají stejné. GPU vykresluje posun bez přepisu vstupu.
- Vyžaduje WebGL2 a dokončený jednosměrný sken 360° s nulovým pivotem, počty bodů otáček a známým směrem. Velké mezery nebo přeházená data mohou bránit odhadu. Neukládá kalibraci do skeneru ani ji nepřenáší do skládání. Výhradně boční korekce, bez náklonu nebo posunu Z.
- Čitelný zdroj jádra a ovládání `axis-4.8.0.js`, test skutečného balíčku `node test-axis-4.8.0.cjs`. Oba směry rotace, −64 a +37 mm, nulová korekce a neúplná otáčka. Chromium, skutečný sken, export před a po, kontrola souřadnic, zapamatování posunu, šířka těla na mobilu 390 px. Veřejný balíček stažen a porovnán, v izolaci ověřena instalace, opakování, blokace skenem, chybové stavy, obnovení zálohy i kontrola restartu. Živý HUB2 a fyzické zařízení neověřeny.
- Program pro nasazení HUB2 1.3.0 vyžádá jednorázově heslo sudo. Zdroj řízení skeneru a kontrolované API 4.7.0, panel 1.3.1, MSI i aktualizátor beze změny. Web a souhrnný instalátor 4.8.0. Instalátor stále zahrnuje restart RPi po kontrole klidového stavu.

## 4.7.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `6d7c57d5519b5db85eb57ac8009a689839215f27 ORBIS-All-4.7.0.sh 70186a618200c07c1fcbc84c608a8352d443451549dc05221402234886a762f7`
- Zdroj RPi `43cdb49c3e5a94fa8d9180522004736a127ff5b0`. Web a kontrola po restartu hlásí ORBIS 4.7.0. Panel zůstává 1.3.1, HUB2 a MSI mají obsah 4.6.0, aktualizátor zůstává 1.1.0.
- Plynulé skenování s nativním STEP C v obou směrech a 360° včetně HD. Při růstu fronty, zpoždění převodu nebo zápisu se mění cíl na 70 % či 40 % profilu. Po sekundě nízké zátěže plynulý návrat k profilu. Řízení podle historie STEP bez enkodéru. Web ukazuje faktor, metadata obsahují adaptive_speed. Převod za chodu zpracovává nejvýše 32 rámců v dávce a při zpoždění vyhledává v historii binárně. Po zastavení se dočte zbytek.
- STOP, dohled procesu motoru, kontrola senzorů, ochrana historie, přetečení a limit 2 s bez pokroku zůstávají. Regulace nemění frekvenci LiDARu. Sken může trvat déle a zabrat více místa. Trvalé přetížení může vyvolat ochranné zastavení.
- Ověřeno stažení a shoda balíčku, 88 testů Python včetně šesti nových, kontrola JavaScriptu a simulace GPIO. Při zatížení prošlo 20 průjezdů se zpomalením na 40 %, návratem na 100 % a návratem na výchozí krok. Simulace HD 360° dosáhla 70 % a následně 100 %. Ověřen STOP při zpomalení a zastavení při blokaci převodu na 2,38 s. Test webu vyžadoval doplnění simulace DOM v `1773abd38e51b2483b0db304d2b2238f45ea6c31`, poté prošel. Předání pro Compute ověřeno bez připojení k síti.
- Simulována instalace z předchozího serveru i z 4.6.0, opakování, blokace při skenu, chyba SSH, obnova souborů a kontrola po restartu. Fyzický motor, živý MSI/HUB2 a hodinový venkovní sken neověřeny. Instalaci spouštěj po dokončení práce a přenosu dat.

## 4.6.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `a0d5d003a8c1b1c07428fe270257e9290ce36f2b ORBIS-All-4.6.0.sh f1fc996fd22b5d92128d1925bf091f61c318a5e4fe3c0161ac62068fe7193280`
- ORBIS 3D Studio na HUB2 skládá stanoviště z archivu. Přidává automatické zarovnání ve webovém workeru, ruční posun a rotace, ICP, kontrolu překryvu, místní uložení a export viditelných vrstev. Stahování z archivu, exporty Studia a hlavní panel RPi používají čitelný název podle projektu a UTC, pokud mají potřebná data. Interní soubory MSI a synchronizační ID zůstávají.
- Přechod z 4.5 vyžaduje jednorázové sudo na HUB2 kvůli nové verzi omezeného instalačního programu. Aktualizátor beze změny. Vyžaduje WebGL2.
- Veřejný balíček stažen a porovnán. Simulace instalace, běžícího skenu, selhání SSH a RPi, obnovy a opakování prošly. Chromium s lokálním archivem, 3 vrstvy, obnovení, export a šířka 390 px. Test na měření a uměle posunuté a otočené kopii o 24° dal korekci −23,998° a RMS shodných párů po dopasování 0,95 cm. Oddělená skutečná stanoviště, živá síť a fyzické nasazení neověřeny.

## 4.5.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `81fdc0073fc30eae2499dc095c27f40e68dc01f4 ORBIS-All-4.5.0.sh 8607f8af00a4008cf29ce680255a420b9dd64be38cd2e09b509fc55195b7296b`
- Web skeneru předává ID skenu tlačítkům Studio a ORBIS. HUB2 otevře odpovídající archivní PLY, bez ID nejnovější dostupný. Nedostupný sken nabídne opakování a výběr jiného. Ve 3D Studiu je výběr skenů a odkaz na tentýž sken v lokálním Studiu.
- Program HUB2 1.1.0 aktualizuje známou verzi 1.0.0 po jednom potvrzení sudo. Oprávnění a pravidlo sudoers beze změny. Vyžaduje dosah na hostitele HUB2 z prohlížeče v LAN, port 4001. Zpět se přechází přes lidar.local:8768. Soubory a úpravy se tlačítky nepřenášejí.
- Publikováno a ověřeno stažení, simulace instalace, opakování, zálohy i chyb. Chromium s lokálními daty, deset šířek, cílový, poslední, chybějící a neplatný sken, zobrazení 105 361 bodů a přepnutí skenu. Fyzická zařízení a živá LAN dosud neověřeny.

## 4.4.1 · 27. 12. 2026

- Commit, balíček a SHA-256 · `867316000be48984a817f8dc04699d71906c23e7 ORBIS-All-4.4.1.sh 16998ea3353b64cf5e7e5b83eb644f151ea15e6cb34bc14ecbe6ca364f74fe02`
- Web RPi ukazuje verzi balíčku ORBIS z instalátoru v hlavičce na notebooku i telefonu a v názvu karty. Původní pevný údaj V2.13.0 patřil HanzScanu. Verze API a LCD zůstávají samostatné. Oprávnění, požadavky a program pro HUB2 jsou stejné jako u 4.4.0.
- Publikováno, ověřeno stažení a SHA-256, simulovaná instalace i chybové stavy, změna čísla při dalším vydání a zobrazení v Chromiu při deseti velikostech okna. Na fyzickém RPi zatím neověřeno.

## 4.4.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `c3dc44eb57dd4437559a063bd9e38cfc9dcfae98 ORBIS-All-4.4.0.sh cf9e61c7b2982decb99359f55d808581bf29af6cdcc6a9ca49fd211570ec7848`
- HUB2 nasadí při prvním běhu po potvrzení sudo omezený program 1.0.0. Opakování používá sudo -kn pro přesný příkaz. SSH na HUB2 vyžaduje funkční klíč. Skener, model a Studio zůstávají na dosavadních verzích.
- Instalaci schválených změn dvou souborů dashboardu provádí program vlastněný rootem. Ověří cesty, při změně uloží zálohu do /var/backups, restartuje službu a při chybě zkusí obnovu. Nový obsah programu vyžaduje schválení správce. Podrobnosti viz README.
- Publikováno a ověřeno stažení. Izolovaně ověřena první instalace a opakovaný běh bez výzvy, odmítnutí symlinku, úklid při chybě pravidla, HTTP rollback a simulace aktualizace včetně chyb. Sudo, visudo, služby a síť zařízení simulovány. Skutečné nasazení nepotvrzeno.

## 4.3.1 · 27. 12. 2026

- Commit, balíček a SHA-256 · `780e0b3d8dc8dc452c6c22ea8c14e18e5dba5d50 ORBIS-All-4.3.1.sh 67ebd282fa26f0b895cd3c97f4f9dd8d00befa94906acad1627d2f9bf182535a`
- HUB2 podporuje společný import authorized a external_request a existující kontrolu lan_authorized(handler) s návratem 403. Větev AI se vkládá až za tuto kontrolu. Zachována podpora přímé kontroly authorized(handler, controls=True).
- Kontrola kompatibility dashboardu běží před přípravou Pythonu a CLIP na MSI a znovu před instalací. Požadavky, rozložení skeneru a pravidla restartu zůstávají jako ve 4.3.0.
- Publikováno a ověřeno stažení. Testy na sedmi variantách včetně dodaného vzoru s náhradní funkcí lan_authorized, zamítnutí před voláním AI, devět odmítnutých variant a simulace instalace včetně chyb a opakování. Celý živý backend ani fyzický restart nebyly ověřeny.

## 4.3.0 · 27. 12. 2026

- Commit, balíček a SHA-256 · `d618c94b14aaaf58fb0b932b5a1cf4ae596bb28e ORBIS-All-4.3.0.sh 73740ba24b9e7e5599ef184b04c012d27d3929ff08a6a11eb23bfb247710ee1b`
- Web skeneru na portu 8768. Na šířku od 1220 px jsou vedle sebe nastavení, motor s vodováhou a mračno bodů. Od 820 px dva sloupce, na výšku nebo v užším okně jeden. Pevná hlavička seskupuje připojení a čidla, Studio a STOP jsou vpravo. Zachovává profily a verzi původního ovládání V2.13.0.
- Obsahuje i opravu 4.2.2. Stejné požadavky jako 4.2.1, po instalaci obnov stránku Ctrl+F5. API zůstává 4.2.0.
- Ověřeno stažení, simulace instalace včetně chyb a opakování, Chromium s náhradními daty v 10 rozměrech od 320 do 1920 px, STOP při rolování. Publikováno, fyzický skener a živý HUB2 neověřeny.

## 4.2.2 · 27. 12. 2026 · meziverze bez přepnutí latest

- Commit, balíček a SHA-256 · `eb18a377fff129163de2b51c28cf689e87dbc388 ORBIS-All-4.2.2.sh 630dca01939b169099f96cfdf6d8d08a9670c276171bb28a00a124679097211f`
- Instalátor HUB2 rozpoznává autorizaci v upload_map podle struktury Pythonu. Zachová kontrolu controls=True i návrat 403, odmítne neznámou strukturu a vypíše důvod a hash souboru. Vyžaduje původní modul dashboard_birds_access.
- Ověřeno stažení, čtyři varianty adaptéru včetně rozdílného formátování, opakování, 403 bez volání AI a šest odmítnutých variant. Přesná odchylka na živém HUB2 dosud neověřena.

## 4.2.1 · 26. 12. 2026

- Instalátor 907f20a1533c28e340cbe1d5e472eb77d215994b · SHA-256 `69ee3459a9f4b7ab8ae5d8062940dd105c6c7984f2205ca300cff499d2914fac`. Při přítomnosti pravidla 99-orbis-reboot vynechá sudo -v. Samotný restart nadále vynucuje sudo -n. Server API zůstává 4.2.0. HUB2 beze změny.
- Nastavení SSH 1.0.0 · 6883c04b8e342d9b96c4c17e531e13ea8678faa2 · SHA-256 `cd085f8c3470c8acf091902a84ca1a92b956774861eec7297cd8cb4de20597d6`. Jednorázově vyžaduje přístup bird a sudo, podrobnosti a omezení v README.
- Publikováno a ověřeno stažením. Simulace zahrnula opakování nastavení SSH, aktualizaci bez sudo -v, aktivní sken, chybu spojení a rollback. SSH server, sudoers a restart na fyzickém RPi dosud neověřeny.

## 4.2.0 · 26. 12. 2026

- [Instalátor MSI + HUB2 + RPi](https://github.com/H0nz4k/lidartest/commit/ced57bf51e711a03402f52fb51f8f77ace93c044) přes aktualizátor 1.1.0. SHA-256 je `a7c95346d7f2d0e21a6db681ba2c943bf13f4ac4347f32b2439158c93f38607c`.
- Automatický restart skeneru po instalaci, dvojí kontrola klidu, zámek nových skenů na serveru od 4.2.0. Při první migraci ponech skener v klidu. Vyžaduje sudo na RPi, linger a automatický start služeb.
- MSI ověří nový boot, soubory, procesy serveru a panelu, API, HOLD 360° a živá data LiDARu. Výsledek se zapisuje na MSI i RPi. Při neúspěchu se restart neopakuje.
- Publikováno na GitHubu, ověřeno stažení a SHA-256. Simulace obou variant HOLD zahrnula úspěch, opakování, chybu SSH, návrat souborů při chybě a aktivní sken včetně pozdního startu. Samostatně ověřeno odmítnutí stejného bootu, nestabilní služby, jiné verze a chybějících dat. Instalace ani restart na fyzickém RPi zatím neověřeny.

## 4.1.0 · 26. 12. 2026

- [Společný instalátor](https://github.com/H0nz4k/lidartest/commit/658355f536ba8426cf2b0386a4d74dfe9a472635) přes stávající aktualizátor 1.1.0 zahrnuje MSI, dashboard HUB2 a software RPi. Instalátor AI a Studia vychází z 4.0.1. Adresa aktualizačního příkazu se nemění.
- SHA-256 balíčku je `b3edff10256245622e4285a93f0b4ac81171b6e8bfadb6a808302b2969d77bae`.
- [Zdroj skeneru](https://github.com/H0nz4k/lidartest/tree/984fd2d28fa3fedf1a4bfb11ad26fdb12b9dbb9d/orbis) zahrnuje panel 1.3.1, server, web, nástroje skenování a stávající přenosový modul. Kontrola SHA-256 jednotlivých souborů, dvě kontroly klidového stavu, záloha a obnova při chybě výměny. Bez restartu RPi. Změna panelu a serveru se projeví při příštím startu.
- Ověřeno na kopii zdrojů v izolaci pro oba spouštěče UART HOLD 360°, včetně opakování, blokace skenováním, selhání SSH při nasazení HUB2 a obnovení původních souborů po chybě zápisu RPi. Testy test-compute.py a test-web-projects.py prošly. SSH, hardware a CUDA byly při integrační zkoušce simulovány. Skutečné nasazení není ověřeno.
- Nutný je přímý přístup MSI přes SSH na HUB2 i RPi. Jednotlivé stroje nemají společný návrat změn. Podrobnosti jsou v [návodu](README.md).

## 4.0.1 · 26. 12. 2026

- [Instalátor pro HUB2 a MSI](https://github.com/H0nz4k/lidartest/commit/1782e38055c361c00a2b062879781b6452f3e4a9) zapisuje průběh kontroly CUDA, nasazení dashboardu, instalace agenta a jeho spuštění. Po dokončené instalaci uloží verzi a commit na MSI. Kód rozpoznávání oproti AI 4 zůstal stejný.
- SHA-256 balíčku je `4471591f48653957d9c68d2ae96a4c861d7cfe2c3ff7eb7622d4915b7b1f5763`.
- [Aktualizátor 1.1.0](https://github.com/H0nz4k/lidartest/commit/df9fbcd09da3fccabce36f3b3d37b67f425e7fd9) přidává protokol v UTC s identifikátorem běhu, režimem, verzí, commitem, kontrolním součtem a výsledkem. Odděluje dokončení instalace od pozdějšího ukončení agenta.
- Ověřeno stažení balíčku a shoda bajtů, syntaxe Bash, v simulaci neúspěšné SSH i dokončená instalace. Vyžaduje Compute s CUDA na MSI a SSH na HUB2. Při změně se restartuje dashboard. Stav instalace na skutečném HUB2 není ověřený. Software skeneru se nemění.

## Dřívější vydání · 26. 12. 2026

- [Aktualizátor 1.0.0](https://github.com/H0nz4k/lidartest/commit/a6a58409561f2a47629bf57f415547ef134ae493) zavedl výběr stabilní verze přes latest.txt, ověření SHA-256 a režim --check.
- [AI 4](ORBIS-AI-4-HUB2.sh) přidala dělení souvislých ploch, hledání válcových objektů a pracovních desek. Výsledky jsou odhady. Testováno na reálných datech přes CPU.
- [AI RTX](ORBIS-AI-RTX-HUB2.sh) přidala rozpoznávání z více pohledů a frontu mezi HUB2 a MSI.
- [Studio EDL + GLB](ORBIS-Studio-EDL-GLB-HUB2.sh) přidalo export GLB a dosah stínování.
- [EDL](ORBIS-EDL-HUB2.sh) zpřístupnilo Studio v archivu.
