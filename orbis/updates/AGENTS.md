# Trvalé pravidlo vydávání ORBISu

- Každou změnu verzuj a zapisuj do CHANGELOG.md. Uváděj datum, dotčené komponenty, změny, požadavky, ověření, omezení a stav nasazení. Rozlišuj simulaci, publikaci a skutečnou instalaci.
- Balíčky i aktualizátor verzuj samostatně podle MAJOR.MINOR.PATCH. Již vydané balíčky neměň. Ulož novou verzi do GitHubu. Ke každému vydání uveď commit a SHA-256 balíčku.
- Zachovej stálou adresu update.sh a formát latest.txt. Na nový balíček přepni až po ověření staženého souboru, selhání i úspěšné instalace v dostupném prostředí. Po přepnutí spusť --check z veřejné adresy.
- Zapisuj průběh i výsledek na MSI. Nepublikuj soukromá data, adresy domácí sítě, tokeny ani přihlašovací údaje. Při chybě neoznačuj vydání za nainstalované.
- Uživateli vždy dej jediný kompletní příkaz pro Git Bash bez ručního stahování nebo doplňování verze.
