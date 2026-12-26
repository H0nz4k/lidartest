# Jedním příkazem aktualizovat ORBIS Studio a AI

V Git Bash na MSI ukonči předchozí ORBIS AI klávesami Ctrl+C. Spusť stejný příkaz při první instalaci i při každé aktualizaci. Pokud HUB2.local nefunguje, nahraď ho adresou HUB2.

```bash
curl -fsSL "https://raw.githubusercontent.com/H0nz4k/lidartest/orbis-1.2.0/orbis/updates/update.sh?t=$(date +%s)" -o ~/orbis-update.sh && bash ~/orbis-update.sh hanz@HUB2.local
```

Po prvním stažení stačí `bash ~/orbis-update.sh hanz@HUB2.local`. Kontrolu dostupného balíčku bez instalace spustíš přes `bash ~/orbis-update.sh --check`.

Aktualizátor načte poslední stabilní vydání z `latest.txt`, stáhne daný balíček z konkrétního commitu a zkontroluje SHA-256 a syntaxi Bash. Při chybě se instalace zastaví. Číslo v adrese je název stálé větve pro aktualizace. Verze balíčku se mění nezávisle.

Instalátor vyžaduje prostředí Compute v ~/Compute/.venv s CUDA, funkční SSH klíč a sudo pro instalaci na HUB2. Při změně restartuje dashboard. Okno nech pro zpracování otevřené. Samotného agenta spustíš bez instalace přes `bash ~/ORBIS-AI/start.sh`. Software skeneru Raspberry Pi má vlastní postup aktualizace.

## Publikování dalšího vydání

Nejdřív přidej do stejného adresáře nový kompletní instalátor ORBIS-*.sh a ověř stažené bajty. Potom samostatným commitem změň `latest.txt` na jediný řádek ve formátu `SHA_commitu název_souboru SHA256_balíčku`. Použij celé malé hexadecimální hodnoty a jednu mezeru mezi poli. Ověř vydání přes `--check`. Starší instalátory slouží jako archiv.

## Záznamy

- [Historie vydání](CHANGELOG.md) a [pravidla verzování](AGENTS.md)
- `cat ~/ORBIS-AI/installed.txt` zobrazí poslední dokončenou instalaci z aktualizátoru od vydání 4.0.1.
- `tail -n 30 ~/ORBIS-AI/update.log` zobrazí poslední události na MSI v UTC. Záznamy popisují fáze a výsledek, neobsahují výpis terminálu ani hesla.
