# Živá mapa pro HUB2

Po nastavení synchronizace ORBIS spusť jako hanz z kořene repozitáře
`bash orbis/upgrade-live.sh`. Podklad se načte z existujícího garden.npy
nebo z ~/HanzScan-01-09-ICP.ply. Cestu k PLY lze předat jako první argument.
Při dostupnosti PLY se přidají známé polohy z hlavičky.

Instalátor ověřuje přesnou verzi dvou souborů HanzHubu 1.1.0,
vytvoří zálohu a při změně restartuje dashboard. Skener se nemění.
V LiDARu po tvrdém obnovení vyber Živá mapa. Každých osm sekund se kontroluje
stav archivu a jen změněná mapa se stáhne znovu. Zelená vrstva ukazuje
výběr až 2400 nových buněk posledního připojeného skenu. Počet zbývajících
přenosů pochází z posledního dostupného seznamu na skeneru.
