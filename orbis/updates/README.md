# ORBIS pro HUB2

Aktuální instalátor je `ORBIS-AI-4-HUB2.sh`. Obsahuje Studio s EDL, export GLB i rozpoznávání. Ostatní instalátory jsou historické. Nespouštěj je postupně.

V Git Bash na MSI ukonči předchozí ORBIS AI pomocí Ctrl+C. Z tohoto adresáře spusť `bash ORBIS-AI-4-HUB2.sh hanz@HUB2.local`. Místo hostname můžeš zadat adresu HUB2. Vyžaduje prostředí Compute v ~/Compute/.venv s CUDA, funkční SSH klíč a sudo pro instalaci na HUB2. Skript při změně restartuje dashboard. Okno nech pro zpracování otevřené.

Pro následné spuštění bez aktualizace použij `bash ~/ORBIS-AI/start.sh`. Cíl SSH se uloží lokálně v ~/ORBIS-AI/hub.target.
