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
Reliéf odhaduje povrch z pohledu skeneru. Překryté části mohou chybět.
Předvolby Stůl, Postava a Hlava mají souřadnice konkrétního kancelářského skenu.

### Hloubka · EDL

V Projektech otevři 3D Studio a zapni Hloubka · EDL. Zkus 70–100 %,
přibliž roh místnosti a přepnutím porovnej stejný pohled bez stínování.
Při velmi řídkém skenu zvětši Bod. Posuvník Řez odkrývá vrstvy.
Stínování funguje také pro Otáčky, výřezy a Reliéf.

WebGL 2 ukládá barvu a hloubku nejbližšího vzorku v každém pixelu.
Druhý průchod porovná osm sousedních hloubek. Ortografická kamera má
lineární hloubku, proto se rozdíl přepočte na pixely podle měřítka pohledu.
Chybějící sousedé nic nezastiňují. EDL pouze zvýrazní tvar, nemění
přesnost, počet bodů, export ani živou Potree mapu. Při nedostupném
hloubkovém framebufferu zůstává standardní vykreslení.
Volitelný test vyžaduje Python Playwright a Chromium (`python3 orbis/test-edl.py`).

### Další etapy 3D Studia

- Měření. Výběr skutečného bodu pod kurzorem, vzdálenost v metrech,
  plocha v určené rovině a objem jen s vymezenou základnou nebo uzavřenou sítí.
- Povrchy. Rozšířit dnešní lokální Reliéf o nastavitelný limit délky hran
  a kontrolu mezer. Zachovat přepnutí na původní body.
- Objekty. Pojmenované prostorové výběry uložené na HUB2, vlastní viditelnost
  a export každého objektu. Dnes jsou výřezy uložené v prohlížeči.
- Terén. Oddělit zem od vegetace, ověřit svislou osu, vytvořit výškový rastr
  a vrstevnice s maskou pro neproměřené oblasti.
- Model. Doplnit síťový export GLB pro Blender s jednotkami, osami a původem.
  Současný export PLY obsahuje jen body.
