# ORBIS 1.3.0 · Projekty

Nejdřív na HUB2 jako hanz spusť z kořene repozitáře
`bash orbis/install-projects.sh`. Vyžaduje existující synchronizaci, mapper
a původní soubor HanzScan-01-09-ICP.ply. Při instalaci se obnoví služba
mapování a změněný dashboard. Pokud instalace selže, ještě nepřecházej
na nový panel. Instalace uloží zálohu do ~/orbis-backup.* a instalátor
dashboardu zálohuje změněné soubory v /opt/hanzhub.

Na skeneru s UART HOLD 360° v klidu a s aktivním HOLD jako bird spusť
`bash orbis/update-hold.sh && sudo reboot`. Při restartu se HOLD uvolní.
Po startu ověř v Systém → Informace panel 1.3.0.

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
