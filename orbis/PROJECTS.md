# ORBIS 1.3.1 · Projekty

Nejdřív na HUB2 jako hanz spusť z kořene repozitáře
`bash orbis/install-projects.sh`. Vyžaduje existující synchronizaci, mapper
a původní soubor HanzScan-01-09-ICP.ply. Při instalaci se obnoví služba
mapování a změněný dashboard. Pokud instalace selže, ještě nepřecházej
na nový panel. Instalace uloží zálohu do ~/orbis-backup.* a instalátor
dashboardu zálohuje změněné soubory v /opt/hanzhub.

Na skeneru s UART HOLD 360° v klidu a s aktivním HOLD jako bird spusť
`bash orbis/update-hold.sh && sudo reboot`. Při restartu se HOLD uvolní.
Po startu ověř v Systém → Informace panel 1.3.1.

## Použití

- Projekt v hlavním menu volí umístění následujících měření včetně webových.
  Počáteční volba je Zahrada. Výběr se ukládá do konfigurace panelu.
  Profily a terénní série fungují nezávisle na projektu.
- Dům, Dílna a Les mají vlastní mapy. Nový projekt dostane offline kód.
  HUB2 ho nabídne po přenosu prvního skenu. První vhodný jednosměrný
  360° sken s alespoň 100 obsazenými buňkami určí počátek souřadnic.
  Samostatný sken slouží pouze k archivaci bez mapy.
- Na /lidar otevři Projekty a vyber pohled. Můžeš stáhnout jednotlivé PLY,
  otevřít Potree nebo přesunout sken. Přepnutí pohledu nemění projekt na Pi.
  Přesun je asynchronní. Při odchodu výchozího skenu samostatného projektu
  se zbylé skeny znovu registrují. V Zahradě zůstávají ostatní schválené
  polohy zachované. Staré skeny do konce základní série včetně
  20261225T072652Z jsou pevně přiřazené Zahradě.
- Na Pi vidíš archiv podle původního projektu. HUB2 ukládá přesuny samostatně
  do .orbis/assignments.json. Originály a metadata se nemění.
  Skeny bez označení projektu se počítají do Zahrady, neplatná ID do archivu.
  .orbis/projects.json obsahuje příslušnost, .orbis/projects/<id> stav mapy
  mimo zahradu a .orbis/potree/p/<id> samostatné převody.

## Web skeneru – složky projektů

Na HUB2 aktualizuj přes `bash orbis/install-projects.sh`, pak na skeneru
v klidu s aktivním HOLD přes `bash orbis/update-hold.sh --wait && sudo reboot`.
Obnov stránku na portu 8768. V části Plynulý 3D sken zvol **+ Složka**,
napiš název a stiskni **Vytvořit**. Projekt se vybere i na LCD. Výběr se sdílí
přes panel.json na skeneru a přežije restart bez HUB2. Web načítá změny
z LCD každých 1,5 s. Při prvním spuštění platí poslední projekt LCD,
původní webové složky zůstávají dostupné. Změna se týká dalšího skenu.
Pokud se výběr změní při odpočtu, LCD vyžádá nový start. Při přechodu
z webových složek na verzi 1.3.1 stačí aktualizace skeneru.

V **Zařadit hotový sken** vyber čas a ID, cílový projekt a potvrď přesun.
Jde o logické složky. Původní cesty a metadata hotových skenů zůstávají.
Časy jsou v pásmu Europe/Prague. Na HUB2 se projekt objeví po přenosu
prvního záznamu, aktualizaci indexu a stavu Potree. Zařazení do projektu
samo o sobě nepotvrzuje úspěšné geometrické napárování.

Skener drží názvy a přesuny v ~/hanzscan-data/.orbis-folders.json.
Při požadavku orbis-export-folders předá katalog před seznamem skenů.
Původní orbis-export zůstává kompatibilní. HUB2 ukládá názvy a poslední
použité identifikátory přesunů v .orbis/scanner-folders.json. Nový pokyn
ze skeneru přepíše cílový projekt jednou. Pozdější přesun na HUB2
se zpátky na skener nepřenáší. Základní série 01–09 je uzamčená.
