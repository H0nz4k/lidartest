# ORBIS · zahrada v Potree Core

Na HUB2 jako hanz spusť `bash orbis/install-potree.sh` z kořene repozitáře.
Volitelným argumentem je cesta k původnímu HanzScan-01-09-ICP.ply.
Po instalaci otevři /lidar/zahrada/ na stejném hostu jako HanzHub.
Přístup používá existující ověření vlastníka a důvěryhodné LAN.
Na skener se nic neinstaluje. Změna kódu dashboardu vyžaduje restart jeho služby.
Instalátor ponechá zálohu v /opt/hanzhub a při neúspěšné základní kontrole obnoví soubory.

Časovač orbis-potree.timer kontroluje mapu 20 s po skončení běhu. Přepočet
spustí změna přijatých skenů, poloh, podkladu nebo kódu převodu a prohlížeče.
V /var/lib/hanzhub/lidar/.orbis/potree zůstává předchozí verze i verze mladší 15 minut pro otevřené
prohlížeče, každá vyžaduje přibližně 16 bajtů na bod a 2 MB knihoven.
První spuštění vyžaduje připojení k registry.npmjs.org. Server ověřuje
SHA-256 balíků potree-core 2.0.17 a three 0.154.0. Licence jsou vedle dat
jako potree.txt a three.txt. Prohlížeč načítá data a knihovny jen z HUB2.

Převod používá všechny body podkladu a aktuálně přijatých skenů z map.json.
Zrcadlí Y u nových skenů před aplikací matice stejně jako orbis/live/map.py.
Buňky Potree 1.7 uchovávají celé počty bodů, souřadnice jsou kvantované
po 0,000001 m. Toto číslo neurčuje přesnost měření. Barva stanovišť je
původní RGB ze základní mapy, u dalších skenů se cyklicky střídají čtyři
barvy. Čítač ukazuje počet odeslaný rendereru v aktuálním pohledu, včetně
bodů zakrytých jinými body. V mobilním zobrazení se používá úsporný režim.

Testy bez hardwaru spustíš příkazy `python3 orbis/test-domain.py` a
`python3 orbis/potree/test_potree.py`.

V LiDAR otevři **Stav skenů**. Panel čte chráněný /lidar/zahrada/status.json
po 12 sekundách. Čas začátku vychází z ID, dokončení z metadata.json a čas
zápisu z mtime scan.ply na HUB2. Při obnově souboru se mtime může změnit.
U nových výsledků párování je uveden čas prvního zjištění kontrolou.
Přesný čas konce měření skener neukládá. Dřívější výsledky nemají čas.
Otevřené Potree kontroluje novou verzi po 15 sekundách a zachová pohled.
Diagnostika na HUB2: `python3 ~/.local/lib/orbis-potree/status.py`.
Pozastavení přepočtů a aktualizací panelu: `sudo systemctl disable --now orbis-potree.timer`.

## 3D Studio pro jednotlivé skeny

Na HUB2 s aktivní mapou Potree spusť z kořene repozitáře
`python3 orbis/install-domain.py && sudo python3 orbis/install-domain.py --apply`.
Po obnovení /lidar otevři Projekty a u skenu zvol 3D Studio.
Prohlížeč s WebGL 2 čte přímo archivní ASCII scan.ply (nejvýše 25 milionů bodů,
podle dostupné paměti). Funguje i před spojením s mapou. Otáčky vyžadují
odpovídající metadata.

Vyber Výřez a táhni obdélník. Otoč pohled a zopakuj výběr pro omezení hloubky.
Uložené výřezy zůstávají v daném prohlížeči. Export PLY stáhne body výběru.
Povrch odhaduje povrch z pohledu skeneru. Překryté části mohou chybět.
Předvolby Stůl, Postava a Hlava mají souřadnice konkrétního kancelářského skenu.

### Hloubka · EDL

V Projektech otevři 3D Studio a zapni Hloubka · EDL. Zkus 70–100 %,
přibliž roh místnosti a přepnutím porovnej stejný pohled bez stínování.
Při velmi řídkém skenu zvětši Bod. Posuvník Řez odkrývá vrstvy.
Stínování funguje také pro Otáčky, výřezy a Povrch.

WebGL 2 ukládá barvu a hloubku nejbližšího vzorku v každém pixelu.
Druhý průchod porovná osm sousedních hloubek. Ortografická kamera má
lineární hloubku, proto se rozdíl přepočte na pixely podle měřítka pohledu.
Chybějící sousedé nic nezastiňují. EDL pouze zvýrazní tvar, nemění
přesnost, počet bodů, export ani živou Potree mapu. Při nedostupném
hloubkovém framebufferu zůstává standardní vykreslení.
Volitelný test vyžaduje Python Playwright a Chromium (`python3 orbis/test-edl.py`).

### Měření místností

1. V Měření zvol Délka a vyber dva body. Kliknutí vybere přední bod
   v místě kurzoru nebo nejbližší tečku do přibližně šesti pixelů od jejího okraje.
   Tažením otáčej. Přibliž hrany a ověř značky z více úhlů.
2. Pokud skener nebyl vodorovně, zvol Rovina podlahy. Označ tři vzdálené
   body na stejné podlaze mimo přímku a potvrď Použít rovinu.
3. Ve Výšce označ podlahu a strop. Měří se kolmo na zvolenou rovinu,
   ve výchozím stavu podél Z. Přepni na Půdorys, zvol Shora a Řezem odkryj
   stěny. Klikni na vnitřní rohy postupně po obvodu, první bod neopakuj.
   Výsledek zahrnuje délky stran, obvod a plochu projekce. Pokud jsi změřil
   výšku, také odhad objemu jako plochu krát výšku. U šikmých stropů tento
   odhad neodpovídá skutečnému objemu. Míry jsou dočasné a orientační.
   Změna výřezu nebo osy je smaže.

### Povrchy

Povrchy vytvoří síť ze všech otáček výřezu. Max. hrana omezuje délku
každého spojení ve 3D, Hloubkový skok rozdíl vzdáleností od skeneru.
Na detail stolu vyzkoušej 3 cm a 2 cm, v místnosti začni s 12 cm a 4 cm.
Menší limity mohou otevřít díry, větší mohou spojit oddělené předměty.
Uložit síť PLY uloží celý povrch výřezu v metrech včetně částí skrytých
posuvníkem Řez. Export PLY nadále stahuje body. Měření přepíná na body.

### Další etapy 3D Studia

- Objekty. Pojmenované prostorové výběry uložené na HUB2, vlastní viditelnost
  a export každého objektu. Dnes jsou výřezy uložené v prohlížeči.
- Terén. Oddělit zem od vegetace, ověřit svislou osu, vytvořit výškový rastr
  a vrstevnice s maskou pro neproměřené oblasti.
- Model. Doplnit síťový export GLB pro Blender s jednotkami, osami a původem.
  Export PLY už podporuje body i síť.

### Lokální ICP v jednom skenu

1. Vyber Výřez a táhni kolem jednoho pevného objektu. Otoč pohled a druhým
   výřezem odstraň pozadí. Kliknutí na Lokální ICP bez výřezu spustí výběr.
   U skenu 0737640d můžeš rovnou použít předvolbu U stolu · 03–07.
2. Zapni Lokální ICP. Urči rozsah celých otáček a způsob rozdělení.
   Poloviny rozdělí každou otáčku podle pořadí bodů v PLY, takže při nerovnoměrné
   hustotě nemusí odpovídat dvěma přesným půlotáčkám. Skupiny oddělí první
   a druhou část rozsahu celých otáček. Nutná jsou platná metadata pass_counts.
3. Klikni na Dopasovat. Porovnej Před a Po ze dvou úhlů. Skupiny přepnou
   mezi hloubkou a barvami A (zelená reference) a B (růžová pohyblivá část).
   Medián je obousměrná vzdálenost k nejbližšímu sousedu na stejném vzorku,
   na kterém se poloha hledala. I nesprávná poloha může skóre zlepšit.
4. Export PLY stáhne aktuální stav zvoleného rozsahu s aktivním řezem.
   Pro konečný výsledek zvol Po a Řez 100 %. Vrátit výřez obnoví celý
   výřez. Zavřením Studia zanikne pouze neuložený náhled.
   V archivu ani v projektu se souřadnice nemění.

Výpočet probíhá lokálně v prohlížeči. Limit je 600 000 bodů ve zvoleném
rozsahu výřezu a nejméně 50 bodů v každé skupině. Z každé se vybere až
5 000 bodů. V 50 iteracích ICP používá nejbližší sousedy do 30 cm,
ponechá 84 % nejbližších párů a odhadne posun XYZ a otočení kolem osy Z.
Výsledná transformace se použije na všechny vybrané body B. Neřeší změny
tvaru, nezávislý pohyb více částí ani kalibraci přístroje.

### Uložená dopasování na HUB2

Klikni na **Uložit ICP na HUB2** a napiš název (1 až 64 znaků). Každé
uložení vytvoří samostatnou verzi i při stejném názvu. Při dalším otevření
Studia zvol **Uložená ICP** v záhlaví. Verze se řadí od nejnovější, s časem
v pásmu Europe/Prague. Studio obnoví výřez, rozsah, transformaci, nastavení
posuvníku a pohled bez opakování ICP. **Celý originál** vrací celý sken
bez lokálních úprav. Před/Po porovnává body jen ve zvoleném rozsahu.
Existující možnost Uložit výřez nadále ukládá samotný výřez v prohlížeči.

Verze patří ID skenu i po změně projektu. Jsou dostupné po přihlášení
z dalších zařízení. Ukládají se odděleně v souboru
`/var/lib/hanzhub/lidar/.orbis/fits/<id>.json` pod zámkem a atomickou
výměnou. Do zálohy zahrň tento adresář i zdrojové skeny. Nepřepisují se
PLY, metadata ani mapy. Při změně kontrolního součtu souřadnic či rozdělení
otáček se stará verze nenabídne k použití. Limit je 100 verzí na sken
a 40 navazujících výřezů na verzi. Server vyžaduje oprávnění k ovládání
a stejný původ požadavku jako při přesunu skenu.
