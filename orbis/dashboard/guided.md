# Dopasování na HUB2

Na HUB2 s aktivní synchronizací a podkladem ORBIS spusť `bash orbis/upgrade-live.sh`. Aktualizace restartuje mapovou službu a při změně souborů i dashboard. Nemění nastavení skeneru. Zachová originály v archivu.

V soukromé sekci LiDAR otevři Složenou mapu. Obnovuje se automaticky. Tlačítko Dopasovat sken otevře samostatný pohled shora. Vyber sken podle pražského času, označ pozici skeneru, nastav okruh a zvol Dopasovat. Modrá označuje původní mapu, oranžová návrh. Před potvrzením porovnej několik pevných orientačních bodů. Při nejisté shodě změň bod nebo doplň spojovací sken.

Současně běží jeden výpočet. Nový náhled zneplatní předchozí návrh. Změna mapy mezi výpočtem a potvrzením vyžaduje nové dopasování. Ukládají se jen shody splňující kontroly překryvu, odchylky, prostorových opor, náklonu, jednoznačnosti a vzdálenosti od kliknutí. Zpracování používá původní sken a pracovní mračno na HUB2, prohlížeč dostává vzorek.

Test nad připravenou verzí dashboardu před instalací lze spustit jako `PYTHONPATH=/cesta/k/pripravenemu/dashboardu python3 orbis/dashboard/test_fit.py`.
