# Jedním příkazem aktualizovat ORBIS na MSI, HUB2 a skeneru RPi

V Git Bash na MSI ukonči předchozí ORBIS AI klávesami Ctrl+C. Spusť stejný příkaz při první instalaci i při každé aktualizaci. Pokud HUB2.local nefunguje, nahraď ho adresou HUB2.

```bash
curl -fsSL --retry 3 "https://raw.githubusercontent.com/H0nz4k/lidartest/orbis-1.2.0/orbis/updates/update.sh?t=$(date +%s)" -o ~/orbis-update.sh && bash ~/orbis-update.sh hanz@HUB2.local
```

Po prvním stažení stačí `bash ~/orbis-update.sh hanz@HUB2.local`. Kontrolu dostupného balíčku bez instalace spustíš přes `bash ~/orbis-update.sh --check`.

Aktualizátor načte poslední stabilní vydání z `latest.txt`, stáhne daný balíček z konkrétního commitu a zkontroluje SHA-256 a syntaxi Bash. Při chybě se instalace zastaví. Číslo v adrese je název stálé větve pro aktualizace. Verze balíčku se mění nezávisle.

Instalátor vyžaduje prostředí Compute v ~/Compute/.venv s CUDA, funkční SSH klíč a sudo pro instalaci na HUB2. Při změně restartuje dashboard. Okno nech pro zpracování otevřené. Samotného agenta spustíš bez instalace přes `bash ~/ORBIS-AI/start.sh`. Od verze 4.1.0 aktualizuje stejný příkaz i software připojeného skeneru.

## 4.25.0 · Pouze skener z libovolného notebooku

Zastav měření, počkej na uložení a nech skener zapnutý. Git Bash potřebuje SSH přístup na skener. Adresa HUB2 je zde pouze cílem odkazu v hlavičce skeneru. V režimu ORBIS_SCANNER_ONLY se HUB2 ani Compute neaktualizují.

```bash
curl -fsSL --retry 3 "https://raw.githubusercontent.com/H0nz4k/lidartest/orbis-1.2.0/orbis/updates/update.sh?t=$(date +%s)" -o ~/orbis-update.sh && ORBIS_SCANNER_ONLY=1 bash ~/orbis-update.sh hanz@HUB2.local
```

Instalátor zkontroluje klid, zazálohuje soubory, ověří instalaci, znovu zkontroluje klid a po restartu vyžaduje nový boot, správnou verzi API, stabilní služby, GPIO a čerstvá data. Čekej na „skener ověřen“. Potom obnov stránku Ctrl+F5. Sken se automaticky nespouští. Při chybě zkontroluj ~/orbis-update.log na skeneru a ~/ORBIS-AI/update.log na notebooku.

## 4.24.0 · Přerušené skeny

[Praktický návod pro Studio, místnost, terén, objekty a import z MSI](NAVOD-4.24.0.md)

Volba `ORBIS_PARTIAL_SCAN` s ID jediného ukončeného skenu aktivuje import přes MSI s CUDA. Aktualizuje dashboard HUB2 a přečte uložená data ze skeneru přes SSH. Nemění firmware, neobnovuje pohyb ani nerestartuje skener. Výsledek a originál najdeš pod stejným ID ve Studiu. Běžná automatická fronta nadále vybírá dokončené skeny.

## 4.23.0 · pouze HUB2 z libovolného notebooku s Git Bash

```bash
curl -fsSL --retry 3 "https://raw.githubusercontent.com/H0nz4k/lidartest/orbis-1.2.0/orbis/updates/update.sh?t=$(date +%s)" -o ~/orbis-update.sh && ORBIS_HUB_ONLY=1 ORBIS_SCANNER=off bash ~/orbis-update.sh hanz@HUB2.local
```

Tento režim vyžaduje SSH klíč k HUB2, při změně správce 1.17.0 jednorázově heslo sudo pro hanz. Pořídí zálohu měněných souborů dashboardu a při změně krátce restartuje dashboard. Nevstupuje do aktualizace skeneru ani do prostředí Compute. Proměnná ORBIS_SCANNER=off navíc zablokuje krok skeneru při případném načtení starého balíčku 4.22 z cache. Obvyklý příkaz výše dál aktualizuje všechna zařízení včetně restartu skeneru.

### Jak zobrazit výsledek

1. Obnov stránku HUB2 pomocí Ctrl+F5. V archivu LiDAR vyber u skenu tlačítko 3D Studio s počtem zpracovaných bodů. Výsledek s označením NVIDIA je v této sestavě označen MSI.
2. V hlavičce vyber zdroj. Přednost má kompatibilní výsledek ORBIS 4.22, potom nejnovější dostupná úloha Compute podle ID, nakonec originál. Výběr se týká právě otevřeného pohledu. Při přepnutí se zavře neuložený výběr. Otáčky a korekce osy vyžadují původní data průjezdů.
3. Ve Složit skeny lze pro jednotlivá stanoviště zvolit konkrétní výsledek. Používají se XYZ a barvení Studia. Složení zohledňuje orientaci podle metadat. Staré mapy a výřezy originálů zůstávají oddělené.

Archiv při načítání čte report.json a ověřuje hlavičky i délky detail.ply z `/home/hanz/.local/share/compute/results/<úloha>` (případně COMPUTE_HOME/results) a `/var/lib/hanzhub/lidar/.orbis-full-4.22.0/<sken>`. Dashboard musí mít přístup pro čtení obou cest. Nezapisuje do nich a nevyžaduje kopie ani nový výpočet. Přenáší se jen vybraný detail do paměti prohlížeče v rámci stávajícího ověření uživatele. Soubory reportů se neposílají. Mimo Studio zůstávají původní úložiště zachována.

Po instalaci zkontroluj výpis ID a počtů na HUB2. Pokud výsledek v terminálu je a v archivu chybí, ověř uživatele služby a ProtectHome, protože kontrola v terminálu běží jako hanz. Test vedle balíčku spustíš příkazem `python3 test-results-4.23.0.py`.

## Originály na MSI · 4.22.0

Agent ORBIS AI po startu zkontroluje dokončené skeny na HUB2. Bere jeden po druhém od nejnovějšího, včetně starších nezpracovaných originálů. Při prázdné frontě čeká 60 s. Pro přednostní sken nastav před spuštěním proměnnou `ORBIS_FIRST_SCAN` na ID složky. Windows po potvrzení tohoto skenu otevře PNG. Vypnutím agenta se zastaví i fronta. Po opětovném spuštění zkusí nedokončené přenosy od začátku. Běžící agent při chybě odloží sken na 15 minut.

- Vstupem je archivní ASCII scan.ply v metrech, stav complete, do 25 milionů bodů a 2 GiB. Porovnává se počet v metadatech, hlavičce a souboru. MSI vyžaduje PyTorch CUDA s podporou scatter_reduce_. Při instalaci otestuje operace na GPU. CPU načítá soubor a kreslí PNG. GPU aplikuje korekce průjezdů a flip_z, vypočítá těžiště všech obsazených 5mm buněk a síť nejbližších měření v úhlové mřížce 1440 × 720 s hranami pod 10 cm. Síť může obsahovat mezery. Výpočet zachovává i izolované buňky. Automatická klasifikace scény není součástí tohoto kroku.
- Výstup je na MSI v `~/ORBIS-AI/results/4.22.0/<ID>/` a na HUB2 v `/var/lib/hanzhub/lidar/.orbis-full-4.22.0/<ID>/`. Zahrnuje detail.ply a surface.ply (binární XYZ, metry), preview.png a report.json. HUB2 ukládá i manifest.json. Prohlížení přes soubory, rozhraní Studia zůstává stejné. Výsledky staršího Compute zůstávají oddělené. Počítej s místem pro celý archiv výsledků na obou strojích.
- Log `~/ORBIS-AI/full.log` na MSI. Úspěch potvrzuje řádek „HUB2 potvrzeno“. Přenos používá stávající SSH klíč hanz, zápis do archivu a kontrolu SHA-256 oběma směry. Zdroj zůstává v archivu. Další průchod porovnává velikosti a časy zdroje a velikosti výstupů.
- Izolovaný test na Linuxu s PyTorch, NumPy a Pillow spustíš příkazem `python3 test-full-4.22.0.py scan.ply POCET_BODU` ve složce s full422.py. Záměrné přerušení může vypsat BrokenPipeError, konečný výsledek má být PASS.

## Držení hlavy od 4.21.1

Po zapnutí skeneru je hlava volná. Stisk nebo otočení enkodéru v klidu zapne HOLD na 60 sekund od posledního vstupu. Start skenu zruší časovač a převezme motor. Během skenu se HOLD nezapne, stisk dál funguje jako STOP. Po skenu zůstane hlava volná až do dalšího vstupu.

Aktualizaci spusť mimo sken. Balíček restartuje RPi a kontroluje připravenost pohonu i při vypnutém HOLD.

## Další stanoviště a profil HanzScanu od 4.21.0

V 3D Studiu otevři Složit skeny, zarovnej výřezy, převezmi výběr a zvol Síť a další stanoviště. Začni bez doplnění otvorů. Pod modelem vyber oblast. Při vypnuté volbě Okraje uvidíš růžově pouze cíl, i přes přední stěnu. Na mapě jsou původní stanoviště modře v pořadí viditelných vrstev a návrh žlutě. Úhel roste od +X k +Y kolem cíle. Z vychází z výšek původních stanovišť v soustavě scény.

Plánovač seskupuje otevřené hrany a porovnává pohledy po 15°. Zohlední směr hran, normály, odlišnost od dosavadních pohledů a průsečíky paprsků s aktuální sítí. Vyžaduje viditelnost aspoň 60 % z nejvýše 12 vzorků oblasti. Nabídne až tři oblasti. Hrana může být hranicí výřezu. Předpokládá počátek jednotlivých skenů ve skeneru. Nezná nezměřené překážky, okolí mimo výběr ani přístupnost terénu. Před skenem ověř výhled a ponech v záběru pevné společné body.

Odstup je vodorovná vzdálenost od cíle. Výchozí odhad podle nejdelší strany obálky sítě je 1 m pod 1,6 m, 2,2 m pod 5,5 m a jinak 4 m. Úprava čísla změní jen doporučenou předvolbu. Na točně 360° nastav ručně odpovídající profil s rampou 800.

| Odstup | Profil | Otáčky | HD | Outdoor |
|---|---|---:|---:|---:|
| 0,5 až pod 1,5 m | Dřevo · detail | 24 | 50 | 5 mm |
| 1,5 až 3 m | Strom | 18 | 75 | 10 mm |
| nad 3 až 6 m | Pozemek | 12 | 100 | 10 mm |

Skener se automaticky nespouští. Aktualizace programu HUB2 1.16.0 může vyžadovat jednorázové schválení. [TODO](TODO-4.21.0.md).

## Povrch vybraného předmětu od 4.20.0

V 3D Studiu otevři Složit skeny, zarovnej vrstvy a převezmi výběr jednoho předmětu. V sekci Povrch objektu začni krokem 30 mm a stiskni Vytvořit síť. Pracuje se s výřezy viditelných vrstev. Výpočet běží v prohlížeči a nemění archiv ani uložený výběr. Při limitu 3 milionů bodů zmenši výřez. Při limitu 65 tisíc obsazených buněk nebo 300 tisíc uzlů pole můžeš také zvětšit krok.

- Jemnější krok zachová víc podrobností, v řídkých datech vznikne víc děr. Příliš hrubý může spojit i různé předměty. Vyhlazení posouvá odhad k lokálním tečným rovinám.
- Tyrkysová síť je aproximací v okolí vzorků. Okraje zobrazí růžově volné hrany. Doplnit malé otvory je ve výchozím stavu vypnuté. Oprava zkouší jen krátké smyčky 3 až 8 hran s malým poloměrem a podobnými normálami. Oranžové trojúhelníky jsou dopočtené. Zkontroluj, zda neuzavírají skutečný otvor.
- Tažením otáčej, kolečkem přibližuj, Shift s tažením posouvá pohled. OBJ používá metry a skupiny supported a případně inferred. STL obsahuje milimetry a obě skupiny spojuje. Pro tisk ověř rozměry, orientaci, tloušťku a průsečíky. Počet volných hran sám o sobě nepotvrdí tisknutelnost. Objem se neurčuje.

Program HUB2 1.15.0 může vyžadovat jednorázové schválení. [Otevřené úkoly](TODO-4.20.0.md).

## Skládání částí a pokrytí od 4.19.0

V 3D Studiu otevři Složit skeny. Nejdřív zarovnej různé skeny a vymez stejný předmět v každém z nich. Odstraň okolí, například režimem Kmen. V části Pokrytí stiskni Složit objekt a ověřit pokrytí. Volba spodního pásu vyřadí jednu výšku buňky nad nejnižším bodem všech vstupů. Použij ji jen u vodorovné podložky těsně u spodního okraje výřezu.

Vyber kandidáta a ověř XY, XZ a otočený náhled. Modře je buňka z jednoho skenu, zeleně z více. Čísla udávají počet bodů po vrstvách. Krok Auto je zde 20 mm, hrana buňky je dvojnásobek kroku. Společný podíl se počítá pouze z obsazených buněk a závisí na zarovnání a velikosti buňky. Není to úplnost povrchu. Chybějící geometrii nedoplňujeme.

Návrh dalšího stanoviště míří doprostřed největší vodorovné mezery mezi směry skenerů od středu obálky vybraných buněk. Platí jen pro původní lokální souřadnice s počátkem ve skeneru. Úhly rostou od +X k +Y. Viditelnost ani přístupnost místa nejsou ověřené.

Převzít uloží výběr do aktuálních vrstev, pak ulož sestavu nebo exportuj Sloučené PLY. Zrušit vrátí původní výřezy. Limit je 30 různých skenů, 3 miliony bodů, 120 tisíc buněk. Nabízí se až 12 skupin s minimálně 80 body v každé vrstvě. Slabé vrstvy případně skryj. Aktualizace programu HUB2 1.14.0 může vyžadovat jednorázové schválení. [TODO](TODO-4.19.0.md).

## Venkovní tvary od 4.18.0

V 3D Studiu otevři Složit skeny a omez půdorys i výšku na jeden předmět. V části Venkovní tvary začni krokem 20 mm a stiskni Najít tvar. U více zarovnaných skenů proběhne výběr v každém pohledu zvlášť.

- Kmen sleduje změny polohy a poloměru ve vodorovných řezech. Průměr je odhad z viditelných oblouků. Zkontroluj ho proti skutečnému měření.
- Válec vyžaduje stálý profil podél zvolené osy X, Y nebo Z. Krátký oblouk nebo posun středu může vést k odmítnutí.
- Plynulý povrch spojuje části podle lokálních normál. Vyzkoušej u nerovné kůry.
- Tenké přímé prvky hledají osy v prostoru včetně šikmých. Dvě osy mohou být i dvě hrany jednoho profilu.

Zkontroluj výběr z více stran, oprav ho štětcem nebo lasem a exportuj PLY. Chybějící strana se nedopočítává do dat. Původní archiv zůstává beze změny. Výpočet běží v prohlížeči. Zmenši výřez při překročení limitu 3 milionů bodů nebo 120 tisíc buněk plynulého povrchu.

Nová verze programu HUB2 1.13.0 vyžaduje jednorázové schválení. [Otevřené úkoly](TODO-4.18.0.md).

## Ruční výběr od 4.17.0

V 3D Studiu otevři **Složit skeny**, vymez půdorys a případně výšku. Nech viditelné pouze výřezy, které k sobě patří. Po zarovnání můžeš použít **Vyčistit**, pak **Upravit výběr**.

- **Kliknutí** hledá v okruhu 8 obrazových bodů nejbližší zásah a vybere celou předpočítanou geometrickou část nebo plochu včetně zakrytých míst. Při slabé hlavní ploše nebo překročení limitu rozdělení zůstane štětec a laso.
- **Nahradit** zahodí předchozí výběr. Po změně se přepne na **Přidat**. **Odebrat** upraví jen zasažené body. Zapni **Okolí**, pokud chceš přidávat i původně vyřazené body. Štětec a laso mohou vrátit body z celého výřezu. Kliknutí pracuje s částmi spočítanými při otevření editoru.
- **Štětec** ovládáš tažením a posuvníkem poloměru, **Laso** tažením uzavřené křivky. Pro každý blok 3 × 3 pixelů se hloubka měří od nejbližšího zobrazeného povrchu při aktuálním natočení. Výchozí dosah je 2 cm. Volby 5 mm, 5 cm a **Skrz vše** použij podle řezu. Otvorem v mračnu lze zasáhnout zadní stěnu. Před převzetím ověř pohled z boku.
- **Otáčet** uvolní pohled pro tažení. Kolečko přibližuje, Shift a tažení posouvá. **Zpět** a **Znovu** drží až 24 kroků jen během otevřeného editoru. Při otevření nad maskou je prvním dostupným krokem zpět celý výřez. **Zrušit** vrátí přesný stav při vstupu.
- **Převzít** použije masku. **Uložit sestavu** uloží konečný výběr v tomto prohlížeči. Horní **Sloučené PLY** uloží vybrané body bez redukce duplicit. **Objekt PLY** spojí alespoň dvě vyhovující stanoviště s kontrolou překryvu. Tlačítko **Vyčistit** znovu počítá od původního výřezu a nahradí ruční masku.

Limit editoru jsou 3 miliony bodů před čištěním a 12 milionů pixelů pohledu. Každá ponechaná vrstva potřebuje aspoň 80 bodů. Volitelně lze slabší vrstvy při převzetí skrýt, aniž se přepíše jejich výřez. Aspoň jedna musí zůstat. Rozdělení pro kliknutí má limit 120 tisíc buněk. V automatickém režimu používá buňku 20 mm. Archivní skeny se nemění.

[Další plán vývoje](TODO-4.17.0.md)

## Povrchy a hrany od 4.16.0

V 3D Studiu otevři **Složit skeny**, vymez předmět a nech viditelné jen zarovnané výřezy. Volitelně použij **Vyčistit**. Potom zvol **Oddělit podle hran**. Nastavení velikosti buňky je společné s čištěním. Auto pro oddělení používá 20 mm. V seznamu vyzkoušej plochy a části na obou stranách plochy 1. Sklon 0° značí vodorovnou plochu, 90° svislou. Znaménko u osy označuje stranu vůči hlavní ploše ve společných souřadnicích.

Tyrkysově jsou ponechané body, oranžově vyřazené včetně dřívějšího čištění. Pro odebrání samotné podložky použij **Ponechat vše kromě výběru**. **Zrušit** vrátí přesný stav před náhledem. **Převzít** nahradí masku pro export. Potom lze uložit sestavu. **Vrátit vyřazené body** obnoví celý výřez včetně bodů odstraněných při čištění. Chceš-li zachovat jeho předchozí stav, ulož ho před převzetím.

Limit je 3 miliony bodů a 120 tisíc obsazených buněk. V každé viditelné vrstvě musí zbýt aspoň 80 bodů. Při větší ztrátě skryj nedostatečný pohled před rozdělením. Plochy jsou geometrické návrhy. U dotyku filtr nechává odstup, může proříznout jeden předmět nebo spojit několik. Na hladké zakřivené tvary se postup nehodí.

[Navržené pořadí dalších prací](TODO-4.16.0.md)

## Odstranění okolí od 4.15.0

V 3D Studiu otevři **Složit skeny**. Vytvoř výřez, najdi další pohledy a převezmi vhodné návrhy. Nech viditelné jen zarovnané výřezy stejného předmětu. V části **Odstranění okolí** stiskni **Vyčistit**. Oranžové body jsou pouze kontrolní náhled toho, co oba exporty vynechají. Přepínač mění zobrazení. Tlačítko **Vrátit vyřazené body** obnoví celé viditelné výřezy bez změny poloh.

Auto použije pro více vrstev buňku 15 mm, pro jedinou 30 mm. Menší buňky snáze oddělí okolí, ale mohou vyřadit i tenké nebo řídké části. Zkus 20 nebo 30 mm a porovnej různé úhly. Každý průchod začíná z celého výřezu. Po změně zarovnání nebo přidání pohledu spusť čištění znovu. Volba Uložit sestavu ukládá i masky do prohlížeče, dokud stačí jeho místní úložiště. Nový výřez nahradí předchozí masku. Původní archiv se nemění.

Filtr pracuje s nejvýraznější souvislou částí a u více vrstev se společnými plochami. Výsledek nemusí odpovídat zamýšlenému předmětu, zejména když ve výřezu dominuje stěna, předměty se dotýkají nebo chybějí spojovací body. V takovém případě zmenši výřez. Limit je 3 miliony bodů a 400 tisíc obsazených buněk.

## Najít v dalších skenech od 4.14.0

1. V 3D Studiu otevři **Složit skeny**. V prvním pevném skenu vyber **1 · Půdorys** a **2 · Výška**. Pokud už jsou další skeny načtené, zaškrtni před výběrem **Vybírat jen v první vrstvě**.
2. Přidej další skeny stejného místa z archivu. Zapni viditelnost těch, které chceš prohledat. **Najít v dalších skenech** porovnává každý s prvním samostatně. Výchozí režim zarovná celé scény. Pokud už polohy sedí, zvol **Použít stávající zarovnání scén**.
3. Klikni na **Porovnat**. Zkontroluj půdorys a bok. **Zpět bez změn** obnoví předchozí výřez a polohu. **Převzít výřez a polohu** nahradí výřez a polohu dané vrstvy a vymaže její historii posunů. Předem si ulož původní sestavu, pokud se k ní chceš vrátit. Ostatní návrhy můžeš projít postupně.
4. Ulož sestavu nebo ponech viditelné jen přijaté vrstvy a vzor a použij **Objekt PLY**. Pro export platí samostatná kontrola překryvu do 3 cm.

Hledání běží v prohlížeči jen pro přidané viditelné skeny. Využívá překrývající se scény a posun předmětu nejvýše 35 cm po zarovnání. Výrazně otočený nebo přemístěný předmět může vyžadovat ruční volbu. Procento vyjadřuje menší z obou podílů vzorkovaných bodů s protějškem do 4 cm. Vysoký překryv mohou způsobit i stěny a další okolní plochy. Při podobných polohách nebo slabém překryvu uprav vzor tak, aby obsahoval výraznou hranu. Výřez je prostorový kvádr, bez automatického oddělení okolí.

## Jeden objekt z více stanovišť od 4.13.0

V 3D Studiu otevři **Složit skeny**. Přidej další pohled a zarovnej celou scénu automaticky nebo ručně. V části **Jeden objekt** táhni po volbě **1 · Půdorys** kolem předmětu a po **2 · Výška** vymez spodní a horní okraj. Výběr se týká všech viditelných vrstev. Pro rozdílné výřezy zobraz postupně jen jednu vrstvu. Půdorys nahrazuje předchozí výřez. Ulož sestavu v prohlížeči.

Zobraz pevný a další pohled, vyber druhý a použij **Dolaď ICP**. U kulatých předmětů ponech zamčenou rotaci. Porovnej hrany z více stran. Zapni všechny požadované výřezy a zvol **Objekt PLY**. Pro každou obsazenou buňku 5 až 40 mm se průměrují středy jednotlivých stanovišť. Pole stations udává počet přispívajících pohledů. Horní Sloučené PLY ponechá duplicity. Zrušení výřezů zachová aktuální transformace.

Limit je 3 miliony vstupních bodů a 400 tisíc buněk. Každý další výřez se musí shodovat alespoň s jedním předchozím v obou směrech na 25 % vzorku a aspoň 30 bodech do 3 cm. Vzorek využívá mřížku 15 mm a nejvýše 20 tisíc bodů. Shoda nezaručuje identitu předmětu. Chybějící povrch se nedopočítává.

## Sestavy od 4.12.0

V detailu skenu zvol **Objekty → Sestavy**. Vyber návrh, otoč scénu a zkontroluj, zda se díly opravdu dotýkají. Blízké předměty se mohou spojit omylem. Automatika hledá pokračování kmene či sloupu a díly navazující na vodorovnou plochu. Neumí doplnit chybějící měření.

Kliknutí na bod sestavy vybere jeho díl. Návrh znovu otevřeš v nabídce Sestavy. Pro vlastní výběr začni skupinou nebo návrhem, vyber další díl a stiskni **Přidat díl**. Tlačítko × odebere díl z náhledu. Lze spojit až osm skupin. **Ukázat vše** obnoví scénu. Vlastní sestava se při úpravě nahradí a při novém oddělení zanikne.

**Rozpoznat · RTX** pošle vzorek vybrané sestavy jako jeden celek. **Export PLY** uloží společné souřadnice XYZ podle aktivního řezu. Pro všechny body nastav řez na 100 %. PLY neukládá rozdělení na části. Originál se nemění.

## Tvary 3D od 4.11.0

V detailu skenu otevři **Objekty → Tvary 3D**. Po oddělení se automaticky vyhodnotí až 4 096 bodů z každé vhodné skupiny. Rozbal seznam a vyber tvar. Uvidíš rozměry nebo počty odpovídajících řezů. Tlačítko **Ukázat vše** obnoví scénu. Tato část funguje přímo v prohlížeči bez RTX. Pro další názor na význam předmětu můžeš použít **Rozpoznat · RTX**.

Shoda vyžaduje stejnou kategorii na vzorku a zvlášť na obou jeho částech. Vzorky pocházejí z téhož měření. Rozměry jsou orientační, zpravidla mezi 2. a 98. percentilem. Oblouk může patřit stromu i sloupu a panel může být část stěny. Nepřesné oddělení, náklon osy, malé skupiny a řídké skeny mohou vést k chybnému nebo chybějícímu návrhu. V případě potřeby zkus výřez nebo změň velikost buňky.

## Oddělení a návrhy z MSI od 4.10.0

V režimu **Objekty** zvol **Automaticky** a buňku 5 cm. Nech vybrané všechny skupiny a spusť **Rozpoznat · RTX**. Studio pošle MSI vzorky až 12 skupin, přednost mají možné kmeny a desky. Pro jinou skupinu ji vyber ze seznamu a spusť rozpoznání znovu. Tlačítko s návrhem a počtem bodů otevře detail. **Ukázat vše** obnoví scénu.

Geometrie popisuje tvar. Vodorovná deska může být část nábytku nebo jiná plocha. Ani opakované oblouky samy nerozliší strom od sloupu. Návrhy CLIP nejsou jisté identifikace. Při neurčeném výsledku ber případné alternativy jen jako vodítko. Přísnější pravidlo pro postavu může vynechat částečně zakrytého člověka.

## Povrchy, šum a objekty od 4.9.0

1. V detailu skenu zvol **Šum → Jemný**. Přes **Jen vyřazené** zkontroluj větve, hrany a další řídké detaily. **Zpět na čisté** obnoví filtrovaný pohled. **Bez filtru** vrátí všechny body v aktuálním výřezu. Archiv zůstává stejný. Filtr se promítne do exportů ze Studia, do uloženého výřezu se nezapisuje.
2. V **Površích** začni se sítí 420 × 210. Pro husté skeny zkus 700 × 350. Doplnění malé mezery používá nejméně šest okolních buněk s podobnou hloubkou, včetně čtyř přímých sousedů. Lze ho vypnout. I potom je výsledná síť odhadem z měření.
3. V **Objektech** začni na 5 cm a volbě **Automaticky**. U slepených předmětů zkus **Přísněji**, u rozpadlých **Spojit sousedy**. Úzké části téhož předmětu mohou způsobit chybné rozdělení. Pokud je skupin příliš mnoho, použij výřez. Limit je 200 běžných skupin vedle nalezených ploch a kmenů. Rozdělení podle geometrie probíhá v prohlížeči. Rozpoznání přes RTX je samostatný krok.

Filtr je při otevření vypnutý. Vyžaduje 2 nebo 5 dalších bodů v okruhu 16 mm + 1 % vzdálenosti, nejvýše 55 mm. Počítá se pro celý sken do 8 milionů bodů a 1,8 milionu obsazených buněk. Počet vyřazených bodů platí pro celý sken. Přepnutí filtru zruší výběr objektu a měřicí značky.

## Korekce osy ve 3D Studiu od 4.8.0

V režimu **Body** otevři dokončený sken 360°. Pro lepší odhad nejprve vyber výřez se dvěma pevnými hranami, například roh stolu nebo budovy. Vynech lidi v pohybu, větve a hladké plochy bez hran. Zvol **Korekce osy → Odhadnout**. Před a Po porovnají shodný pohled. Směry A/B zvýrazní dvě strany měřicí roviny. Posuvníkem můžeš doladit vzdálenost v mm.

Výpočet používá celý prostorový výřez před posuvníkem Řez. Menší medián znamená lepší překrytí vzorku, nezaručuje absolutní přesnost. Návrh se ověřuje na dalších dotazovacích bodech. Vzdálenosti se omezují na 120 mm. Bez přesvědčivého zlepšení zůstane zobrazen původní stav. Odhad neupravuje motor ani kalibraci dalších skenů.

**Uložit posun** si uloží hodnotu v prohlížeči pro tento sken. Nulou ji smažeš. **Po → Export PLY** uloží viditelná XYZ v metrech do nové kopie s příponou _osa_…mm.ply. Body přímo v ose bez určitelného směru zůstávají. Po zavření korekce pokračuješ s původními daty. Instaluj až po dokončení mechanických úprav a ověření připravenosti zařízení pro opětovné zapnutí HOLD.

## Automatická rychlost RPi od 4.7.0

Pro plynulý sken s STEP C funguje regulace automaticky, včetně režimů tam a zpět a Maximum Outdoor. V bloku Motor se vedle STEP C ukazuje Auto a procento okamžitého profilu. Běžně je 100 %. Řízení sleduje frontu rámců, dobu od poslední dávky, zpoždění za historií kroků a počet čekajících zápisů. Při zátěži plynule míří na 70 % nebo 40 %. Po jedné sekundě klidu rychlost opět narůstá. Čas zbývající do konce vychází z původního plánu. Testovací pohyby, DMA a Python nemají tuto regulaci.

V metadata.json najdeš v adaptive_speed počet zásahů slowdowns, nejnižší pozorované procento min_percent a největší pozorovanou frontu backlog_peak. Zpomalení šetří historii kroků. LiDAR posílá dál stejnou rychlostí. Při úplném zablokování převodu na déle než dvě sekundy nebo riziku ztráty dat se pohyb pořád ukončí a zůstane částečný sken.

## Složení zahrady od 4.6.0

Otevři výchozí sken v ORBISu a zvol **Složit skeny**. Přidej další stanoviště s překryvem. Zkus automatické zarovnání a zkontroluj shora i z boku rohy budov, sloupky a jiné pevné body. Při slabé shodě uprav posun a otočení ručně, pak spusť jemné dopasování. Opakující se předměty mohou způsobit chybnou shodu i při nízkém RMS.

Uložení v prohlížeči váže polohy k prvnímu skenu na daném zařízení a adrese. Export PLY spojí viditelné vrstvy bez odstraňování duplicit. Limit je 15 milionů bodů, na mobilu zvol menší filtrované vrstvy. Přechod z 4.5 může jednou vyžádat heslo sudo na HUB2.

Názvy exportů používají projekt_RRRRMMDD_HHMM_typ podle UTC v ID. Při více skenech za minutu přibude rozlišovací kód. Původní archiv zůstává beze změny.

## Propojení Studií od 4.5.0

V hlavičce skeneru otevře Studio místní historii, ORBIS archiv HUB2. Obě tlačítka používají ID skenu ze stavu skeneru. Lokálně otevřený soubor PLY z disku se neodesílá. V ORBISu přepneš sken seznamem vedle názvu nebo otevřeš Studio · RPi. Neuložené výběry a měření se nepřenášejí. Po aktualizaci obnov stránku skeneru i HUB2 přes Ctrl+F5.

Instalátor odvodí adresu dashboardu z cíle SSH na portu 4001 v místní síti. Použij IP nebo název dostupný i telefonu. Návrat na skener předpokládá lidar.local:8768. Přechod z 4.4.x vyžádá jedno potvrzení pro novou verzi instalačního programu. Starý program se pozná podle SHA-256.

### Co umí obě Studia

- HanzScan na RPi umožňuje práci s historií i PLY z disku, srovnání filtrů, hustotu, povrchy, složení více skenů a export sloučeného PLY.
- ORBIS na HUB2 má body, otáčky, EDL, výřezy, povrchy a terén s vrstevnicemi, export PLY a GLB, rozdělení objektů a návrhy CLIP přes MSI. Měří délku, výšku, obvod a plochu. Objem je odhad z půdorysu a výšky. Lokální ICP dopasuje skupiny otáček v jednom skenu.
- Další kroky jsou sdílet výřezy a měření mezi zařízeními a umožnit ruční opravy rozdělení a názvů objektů.

## HUB2 od 4.4.0

První běh přes SSH s přiděleným terminálem požádá účet hanz o sudo pro jednorázovou instalaci. Předem musí být dostupné SSH bez hesla. Stačí jednou pro HUB2, každý notebook potřebuje vlastní funkční SSH přístup a pro plný běh prostředí Compute. Skener má samostatná oprávnění.

Instalátor zavede rootem vlastněný /etc/orbis-hub-update.py a /etc/sudoers.d/99-orbis-hub. Po kontrole visudo se bez hesla povolí jen `sudo -kn /usr/bin/python3 -I -S /etc/orbis-hub-update.py` pro hanz. Program nepřijímá parametry, spouští pouze zabudované aktualizace dashboard_lidar.py a dashboard-lidar.js, používá zálohy /var/backups/orbis-backup-* a při změně restartuje hanzhub-dashboard2.service. Vyžaduje důvěryhodnou cestu k dashboardu pod /opt/hanzhub/dashboard ve vlastnictví roota bez zápisu pro skupinu a ostatní. Odlišné cesty nebo cizí soubory nastavení způsobí zastavení.

Pokud budoucí vydání změní schválený program, bude potřeba nové potvrzení správce. Zrušení přístupu nebo příprava nového schválení na HUB2 po ověření, že jde o soubory ORBISu, se provede přes `sudo rm /etc/sudoers.d/99-orbis-hub /etc/orbis-hub-update.py`. Další instalace nabídne nastavení znovu.

## Volitelné přihlášení bez hesla od 4.2.1

Na každém notebooku jednou spusť v Git Bash při dostupném skeneru

```bash
curl -fsSL --retry 3 https://raw.githubusercontent.com/H0nz4k/lidartest/6883c04b8e342d9b96c4c17e531e13ea8678faa2/orbis/updates/setup-scanner-1.0.0.sh -o ~/orbis-ssh.sh && bash ~/orbis-ssh.sh
```

Skript využije funkční bezobslužný přístup, jinak vytvoří lokální klíč ~/.ssh/orbis_lidar_ed25519 bez fráze a přidá veřejný klíč pro bird@lidar.local. Chraň účet a disk notebooku. Při ztrátě odeber odpovídající veřejný klíč z ~/.ssh/authorized_keys na skeneru. Přístup zahrnuje shell uživatele bird. Pravidlo /etc/sudoers.d/99-orbis-reboot povoluje tomuto účtu ze všech přihlášení bez hesla pouze příkaz sudo /usr/bin/systemctl reboot navíc. Zrušíš je přes `sudo rm /etc/sudoers.d/99-orbis-reboot`. Nastavení nemění přístup na HUB2 ani nerestartuje zařízení. Události najdeš v ~/ORBIS-AI/update.log.

## Skener RPi

Před spuštěním nech skener zapnutý v klidu s aktivním HOLD 360°. Během instalace nezačínej sken. MSI se připojuje přímo přes SSH na `bird@lidar.local`. Jinou adresu lze nastavit proměnnou `ORBIS_SCANNER=bird@HOST` před spuštěním Bash. Potřebná je stávající instalace ORBIS UART HOLD 360°, Python 3, Pillow, gcc a flock. Přenos obsahu skenu není součástí aktualizace.

Instalátor na MSI ověří soubory skeneru podle kontrolních součtů, na RPi provede předběžnou přípravu bez instalace a zkontroluje službu a stav. Ukládání nebo zpracování může vyčkat až 30 minut. Při aktivním skenu, chybě nebo neznámé verzi skončí. Po aktualizaci HUB2 zkontroluje RPi znovu a uloží zálohu do ~/orbis-backup.* na RPi. Stav zapisuje do ~/orbis-update.log na RPi. Při chybě výměny zkusí vrátit soubory skeneru ze zálohy. Změny na HUB2 se tím nevracejí. Po vyřešení problému zopakuj stejný příkaz.

Od 4.2.0 po každé úspěšné instalaci včetně opakované proběhne restart samotného skeneru. Vyžaduje automatický start obou uživatelských služeb, linger a oprávnění sudo na RPi. Heslo může být vyžádáno v terminálu. Před restartem se dvakrát kontroluje klidový stav. Při prvním přechodu ze starší verze nespouštěj sken ani během poslední kontroly. Až server 4.2.0 umí v této fázi dočasně zablokovat nový sken.

Po restartu se MSI přes SSH pokouší asi 210 s ověřit změnu ID startu, kontrolní součty, stabilní procesy serveru a panelu a třikrát stav API včetně verze, HOLD 360° a čerstvých rámců LiDARu. Fyzický obraz LCD se nekontroluje. Pokud kontrola neprojde, instalace se neoznačí jako dokončená a další restart se automaticky nezkouší. Zkontroluj napájení, síť a na RPi spusť `systemctl --user status orbis-scan.service orbis-panel.service`. Instalátor nezahajuje sken ani neaktualizuje systém RPi. Režim --check ověří dostupnost a integritu balíčku bez připojení k zařízením. Při dalších vydáních zkontroluj také revizi zdrojů skeneru a její seznam SHA-256 v balíčku.

## Publikování dalšího vydání

Nejdřív přidej do stejného adresáře nový kompletní instalátor ORBIS-*.sh a ověř stažené bajty. Potom samostatným commitem změň `latest.txt` na jediný řádek ve formátu `SHA_commitu název_souboru SHA256_balíčku`. Použij celé malé hexadecimální hodnoty a jednu mezeru mezi poli. Ověř vydání přes `--check`. Starší instalátory slouží jako archiv.

## Záznamy

- [Historie vydání](CHANGELOG.md) a [pravidla verzování](AGENTS.md)
- `cat ~/ORBIS-AI/installed.txt` zobrazí poslední dokončenou instalaci z aktualizátoru od vydání 4.0.1.
- `tail -n 30 ~/ORBIS-AI/update.log` zobrazí poslední události na MSI v UTC. Záznamy popisují fáze a výsledek, neobsahují výpis terminálu ani hesla.
