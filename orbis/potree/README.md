# ORBIS · zahrada v Potree Core

Na HUB2 jako hanz spusť `bash orbis/install-potree.sh` z kořene repozitáře.
Volitelným argumentem je cesta k původnímu HanzScan-01-09-ICP.ply.
Po instalaci otevři /lidar/zahrada/ na stejném hostu jako HanzHub.
Přístup používá existující ověření vlastníka a důvěryhodné LAN.
Na skener se nic neinstaluje. Změna kódu dashboardu vyžaduje restart jeho služby.
Instalátor ponechá zálohu v /opt/hanzhub a při neúspěšné základní kontrole obnoví soubory.

Jde o snímek mapy v čase převodu. Po dopasování dalších skenů spusť stejný
příkaz znovu a otevři krátkou adresu. Verze jsou ve složce
/var/lib/hanzhub/lidar/.orbis/potree. Starší verze zůstávají pro otevřené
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
