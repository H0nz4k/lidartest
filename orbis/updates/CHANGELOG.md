# Historie ORBIS Studio a AI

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
