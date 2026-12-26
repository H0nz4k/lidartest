# Historie ORBIS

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
