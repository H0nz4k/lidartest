# ORBIS 3D Studio · TODO po 4.21.0

27. 12. 2026 · Navržené pořadí vývoje. Čísla budoucích verzí jsou pracovní.

## Ověřeno při vývoji

- [x] Výřezy z více stanovišť, automatické hledání, vratné čištění a ukládání masek.
- [x] Lokální normály, rozdělení ploch na hranách a seskupení částí mimo hlavní plochu. Náhled, obrácení výběru a export.
- [x] Test desky, svislých ploch a kmene. Oddělené části nejsou automaticky potvrzenými předměty.

## P0 · Před dalším vydáním

- [ ] Ověřit 4.21.0 na fyzickém HUB2 a MSI. Po aktualizaci zkontrolovat dashboard, archiv, náhled na mobilu, agenta CUDA a stav skeneru po restartu. Porovnat původní soubory před a po exportu.
- [ ] V soukromé sadě označit ručně několik skutečných předmětů a sporné kontakty. Měřit zvlášť přimíchané okolí a ztracené body. Vyčlenit kontrolní sken, podle kterého se nebudou ladit prahy.

## 4.17 · Ruční výběr

- [x] Kliknutí na část, štětec a laso. Přidání, odebrání a nahrazení výběru. Hloubkový limit a kontrola překrytých bodů.
- [x] Zpět a znovu během úprav, návrat do stavu při vstupu, uložení konečné masky a kontrola XYZ po exportu.
- [x] Volitelné skrytí slabých stanovišť s počty bodů před převzetím.
- [ ] Ověřit skrývání slabých stanovišť na dalších dvojicích skutečných skenů a dotykové ovládání na fyzickém telefonu.
- [ ] Pro měřítko hloubky při děravých skenech doplnit volitelné uzamčení vzdálenosti podle bodu začátku tahu.

## P1 · 4.18 · Obtížné kontakty a zakřivené tvary

- [ ] Volba jiné opěrné plochy, lokální měřítko podle hustoty, nejisté pásmo styku místo pevné mezery. Vyzkoušet dva předměty vedle sebe, tenkou nohu a hranu desky.
- [x] Výběr kmene po řezech, pevný válec, plynulý povrch a tenké osy. Pět reálných výřezů. Obnova masky a export PLY.
- [ ] Přeměřit kmen v několika výškách a otestovat reálnou trubku známého průměru. Porovnat dvě hrany jedné tyče s dvojicí tyčí.
- [ ] Ověřit párování. Hladký kmen bez významných detailů nesmí vynutit jednoznačné párování.
- [ ] Srovnat s 4.16.0 na ručně označených skenech. Zveřejnit agregované výsledky včetně případů, kdy algoritmus selhal.

## P2 · 4.19 · Celé objekty a kontrola pokrytí

- [x] Prostorové spojování částí podle kontaktů a podpory vrstev. Vratný výběr a export.
- [x] Vizualizace jednotlivých a opakovaných měření, úhlová mezera a návrh dalšího stanoviště.
- [ ] Doplnit kontrolu překážek a skutečné viditelnosti povrchu, měřit pokrytí zdola a shora.
- [ ] Rozlišit hrany stejného profilu a sousední pruty. Nahradit spodní pás odhadem nakloněné podložky. Ověřit více předmětů na skutečné společné desce.
- [ ] Po kontrole geometrie vyhodnotit rozpoznání na MSI s možností neznámého štítku.
- [ ] Změřit čas a paměť v prohlížeči a na MSI, podle výsledku přesunout náročné výpočty do Compute.

## P2 · 4.20 · Povrch jednoho vybraného předmětu

- [x] Prostorová síť vybraného objektu, lokální orientace normál, vyhlazení a oddělené opravy malých děr.
- [x] Náhled hran, kontrola blízkosti vzorků, shoda XYZ v OBJ a STL po převodu měřítka.
- [ ] Zkontrolovat osy a měřítko přímo v Blenderu a sliceru. Ověřit na předmětu známých rozměrů.

## 4.21 · Další stanoviště

- [x] Lokální cíle na otevřených hranách, paprsky proti síti a mapa.
- [x] Doporučení podle odstupu s ruční volbou profilu na točně.
- [ ] Porovnat skutečný přírůstek dat po doměření. Zohlednit překážky z celé scény a výšku stativu.

## Další kontroly a opravy sítě

- [ ] Vyhledat průsečíky, oddělené ostrůvky a nesouvislé vějíře kolem vrcholů. Objem jen u ověřené uzavřené sítě.
- [ ] Umožnit individuální schválení oprav.
- [ ] Ověřit na dalším pohledu zezadu a na skutečných úzkých mezerách.

## P3 · Zahrada

- [ ] Ověřit registraci více stanovišť při návratu na začátek trasy. Zobrazit lokální chyby a umožnit opravit jednotlivé vazby.
- [ ] Oddělit terén od vegetace a vybavení, potlačit duplicity mezi pohledy a zachovat vazbu na původní skeny. Ověřit na samostatné venkovní sadě.
