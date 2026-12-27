# Přenosný prohlížeč ORBIS

## 1.4 · 27. 12. 2026

- Zdroj 57183e56f2245c5abb37f12a2a8994d1a5554d49. Podpora binárního detail.ply Compute v1 s normálami a RGB. Vykreslení XYZ podle výšky, bez druhého zrcadlení u Compute. Zachována podpora 4.22 a ASCII. Bez změny instalátoru.
- Ověřeno v Chromium na reálném výstupu Compute s 396 442 body a na druhém binárním formátu 4.22. Cílový velký výsledek není zde dostupný.

## 1.3 · 27. 12. 2026

- Zdroj afa8bb2ad7bfe5f47593f226ff4cbc0825ce55c6. Načítá lokální ASCII scan.ply po 2 MiB, ověřuje počet a souřadnice, dovoluje obrátit výšku. Zachována podpora detail.ply. Bez změny instalátoru. Bez korekcí průjezdů z metadat.
- Ověření v izolovaném Chromium na náhradním skenu 6 506 158 bodů, zobrazení tří pohledů, výška, zrcadlení, přepnutí na detail.ply a mobilní šířka. Bez fyzického MSI a cílového originálu.

## 1.2 · 27. 12. 2026

- Zdroj 6970e4fe489bf0c332715f99cb2a793336da02b8. Samostatné HTML pro binární detail.ply z ORBIS 4.22. V repozitáři bez dat skenu. Výchozí zrcadlení X, otočení o 90°, synchronní řez, zvětšení jednotlivých pohledů a návod. Volby mění pouze zobrazení.
- Ulož viewer-1.2.html, otevři v moderním prohlížeči a zvol Otevřít detail.ply. Volitelně lze do konstanty packed vložit data PLY v base64 pro použití bez načítání. Bez změny instalátoru a HUB2.
- Chromium v izolaci, vložený vzorek, načtení PLY, zvětšení, přepínače, Escape, šířka 390 px. Orientaci podle skutečné místnosti potvrdí uživatel. Neobsahuje nástroje výběru a síťování z prezentace 1.1.
