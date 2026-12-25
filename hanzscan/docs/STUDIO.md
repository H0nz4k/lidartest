# HanzScan Studio 2.13.0

Studio je součástí webu na Raspberry Pi. Z ovládání otevři **Studio** nebo přidej k adrese serveru cestu `/studio`. Na RPi s V1.2 stačí [aktualizace a start](RPI_V1.md). Studio nevyžaduje internet, instalaci Node.js ani přístup ke cloudu.

## 3D pohled a výřez

V **3D pohledu** otevři soubor z historie nebo místní ASCII PLY v metrech. Pro společnou mapu můžeš znovu otevřít i **Sloučené PLY** z ICP. Ovládání nad scénou zachová úhel pohledu a přiblížení při přepnutí vykreslení stejného výběru.

| Tlačítko | Co se zobrazí |
| --- | --- |
| Náhled ⅛ | Každý osmý bod aktuálního výběru. Na ovládacím panelu skeneru se podíl vzorků mění podle velikosti souboru. |
| Plné body | Všechny body načteného skenu nebo jeho výřezu. Tlačítko vypíná filtr. Už filtrovaný soubor na disku neobsahuje vynechaná měření. |
| Povrch | Odhad obálky vyhlazením obsazených prostorových buněk. Větve se mohou zesílit nebo spojit. Povrch neslouží k měření. |
| Body + síť | Naměřené body s drátěnou obálkou. Měření používá pouze skutečné body. |

**Jak vybrat strom**

1. Zvol **Plné body → Půdorys → Výřez**. Tažením vyznač obdélník okolo stromu. Výběr zahrne celou hloubku zobrazeného řezu včetně bodů za objektem.
2. Přepni na boční pohled. Dalším výřezem můžeš odstranit zem nebo vzdálené větve. Tlačítko **Celý sken** výběr zruší. Změna filtru, záložky nebo zdroje ho také zruší.
3. V poli **Barva** vyzkoušej **Výška · podle výběru**. Barevná škála pokryje rozsah Z vybraných bodů a zůstane stejná v náhledu i na povrchu. Další možnosti jsou pevná výšková škála, vzdálenost od skeneru a hloubka v pohledu. Jde o výpočet ze souřadnic XYZ. Skutečné barvy scény samotný S9 neměří.
4. **Uložit výběr PLY** stáhne XYZ všech vybraných bodů po aktuálním filtru, i když je vidět jen osmina. Pro obrázek s barvami nebo povrchem použij **Uložit PNG**. Původní soubory v historii se nemění.

Povrch se počítá v samostatném vlákně prohlížeče a k vykreslení potřebuje WebGL 2. Při přepnutí na body se rozpracovaný výpočet zruší. Velikost buňky lze zvolit ručně. Studio ji při překročení limitu mřížky nebo počtu trojúhelníků automaticky zvětší a ukáže použitou hodnotu. Pro jemnější detail vyber menší část skenu. Obálka může vyplnit drobné mezery a nezachycuje skutečnou zadní stranu objektu.

## Rentgen

V **3D pohledu** vyber mračno, filtr nebo prostorový výřez a stiskni **Uložit rentgen HTML**. V **Automaticky · ICP** použij stejné tlačítko po spojení alespoň dvou exportovatelných vrstev. Výběr je stejný jako pro sloučené PLY. Pomocná stanoviště s volbou **Jen pro zarovnání** se vynechají.

Stažené HTML otevři v běžném prohlížeči. Funguje offline. Obsahuje souřadnice zvoleného prostoru, proto ho sdílej jen s lidmi, kterým chceš mračno ukázat. Vstupní názvy souborů ani metadata GPS se nepřidávají.

- **Rentgen** zvýrazní pohyblivou vodorovnou vrstvu. **Odkrývání** zobrazí vše pod nastavenou výškou. **Řez 20 cm** ponechá pás ±10 cm.
- Posuvník mění výšku Z v metrech. Tlačítko **Přehrát** spustí průchod, **Oběh** otáčí pohledem. Při více vrstvách přepínej mezi barvou podle výšky a stanoviště.
- Do náhledu se ukládá až milion bodů s 16bitovými souřadnicemi pro každou osu. Během pohybu se pro plynulost vykresluje menší vzorek. Pro měření si ponech původní PLY.

## Přehled

Na panelu skeneru klikni na **Přehled v plném rozlišení** nebo ve Studiu vyber sken a záložku **Přehled**. Studio načte původní `scan.ply` i u skenu s uloženým filtrem. Při otevření místního PLY používá všechny body z vybraného souboru.

- **Půdorys** a **Hustota shora** promítají celé mračno do roviny XY. Jas vyjadřuje počet bodů v obrazovém pixelu v logaritmickém měřítku. Barvy závisí na výřezu.
- **Zepředu**, **Zprava**, **Zezadu** a **Zleva** zobrazují vždy bližší polovinu prostoru od osy skeneru. **Obrátit Z** se přebírá z metadat a mění výšku v bočních pohledech.
- Celkový počet bodů je v záhlaví. Čísla na kartách uvádějí počet bodů ve výřezu. Při automatickém přizpůsobení se měřítko odvozuje ze středních 99,8 % souřadnic každé osy. **Celý rozsah** zahrne při přizpůsobení i odlehlé body. Data zůstávají beze změny.
- Kliknutím zvětšíš pohled. Tažením ho posuneš, kolečkem, dvěma prsty nebo tlačítky + a − přiblížíš detail. Při změně výřezu se projekce počítá znovu z původních bodů v rozlišení plátna prohlížeče (nejvýše 4096 × 3072 px). Šipky ← a → přepínají pohledy, **Esc** vrací mřížku. **Uložit PNG** uloží mřížku 3 × 2 nebo právě otevřený detail.
- Záznam označený **Nedokončený** obsahuje uloženou část skenu po STOP nebo chybě. V historii se objeví až po uložení neprázdného původního PLY. Chybějící otáčky se nedopočítávají.

## Postup po skenu

1. Počkej na dokončení zpracování. Na stránce skeneru se zobrazí půdorys, čtyři pohledy na bližší polovinu prostoru a mapa hustoty. Tyto rychlé náhledy vycházejí ze vzorku.
2. Klepnutím na náhled otevři konkrétní záznam ve Studiu. V historii jsou uzavřené záznamy v adresáři `--data` (výchozí `~/hanzscan-data`) s platným `metadata.json` a hotovým `scan.ply`. Čas se přepočte do místního pásma prohlížeče. Vymazání aktivního mračna historii nemaže.
3. V **Půdorysu** zkus **Zarovnat podle stěn**. Odhad hledá dominantní kolmé linie a otáčí pouze pohled. Při nepravidelném půdorysu dolaď azimut jezdcem. V bočním pohledu zvol **Bližší polovinu** nebo **Vzdálenější polovinu**, aby se stěny nepřekrývaly. **Středový pás** vybírá body do 20 cm na obě strany od roviny pohledu vedené počátkem.
4. Tažením otáčej, kolečkem či dvěma prsty přibližuj. Na počítači posouvej se Shiftem, na telefonu dvěma prsty nebo tlačítkem **Posun**. **Přizpůsobit** centruje pohled podle aktuálního řezu a potlačuje vliv odlehlých bodů na měřítko. Oddálením uvidíš i vzdálenější body.
5. **Měřit** a dva krátké dotyky vyberou skutečné body. Výsledek je přímá vzdálenost v XYZ. Při překryvu se upřednostní bližší viditelný bod. Měř na detailu, zkontroluj výběr otočením pohledu. Rozlišení výpisu v mm neudává přesnost LiDARu. Řez může schovat vybraný bod, při změně řezu se měření vynuluje.
6. **Uložit PNG** stáhne pohled bez ovládacích prvků. Tlačítko **Otevřít PLY** zpracuje vlastní HanzScan ASCII PLY v metrech lokálně, bez odesílání na Pi.

## Zrcadlit Y

Pro nové skeny má webový panel zapnuté **Zrcadlit Y**. V historii používá Studio volbu uloženou u skenu v `mirror_y`. Zrcadlení mění (X, Y, Z) na (X, −Y, Z). **Obrátit Z** ovládá výšku samostatně. Ani jedna volba neotáčí motorem.

1. V **Přehledu** nebo **3D pohledu** zvol půdorys. Natoč ho tak, aby byl dřevník nahoře a stanoviště dole. Podle dalšího pevného bodu mimo tuto přímku, třeba stromu vedle dřevníku, zkontroluj strany. Přepnutím **Zrcadlit Y** porovnej obě možnosti.
2. U starších skenů bez údaje o Y i u samostatného souboru z disku se při otevření zachovají souřadnice ze souboru. Podle potřeby zapni zrcadlení ručně. V historii už Studio ví, zda je barevné nebo filtrované PLY zrcadlené. Při přechodu na původní data zachová stejnou orientaci.
3. Před skládáním nastav stejnou orientaci pro všechna stanoviště. U přidaných skenů ji lze změnit zvlášť. Po změně spusť ICP znovu. **Uložit výběr PLY** i **Uložit rentgen HTML** používají zvolenou orientaci. Původní soubory v historii zůstávají beze změny.

## Outdoor a obrácení osy Z

**Nový sken** — V panelu nastav **Outdoor · 5 mm** pro blízké předměty nebo **Outdoor · 10 mm** pro širší okolí a zvol alespoň dva průjezdy nebo dvě celé otáčky. Při otevření ovládání je **Obrátit Z** zapnuté pro současné uchycení LiDARu. Před startem ho můžeš vypnout. Přepnutí profilu volbu zachová. Studio použije orientaci uloženou u konkrétního skenu. Výchozí filtr je 5 mm.

- Po vypnutí motoru porovná Pi každý bod s body z opačného směru. U jednosměrné točny porovnává liché a sudé otáčky. Pokud zapneš zarovnání, použije se před porovnáním.
- Stačí jeden soused v druhé skupině do vzdálenosti větší z hodnot 20 mm a 1,5 % vzdálenosti bodu od skeneru. V 5 m je to 75 mm. Zůstávají i jednotlivá měření v buňce, pokud našla protějšek. Výstup průměruje takto potvrzené body v buňkách o hraně 5 nebo 10 mm podle zvoleného profilu. Obě velikosti používají stejnou vzdálenost pro vyhledání souseda. Větší tolerance může spojit i odlišné blízké povrchy. Nejde o údaj o přesnosti.
- **Obrátit Z** změní pouze znaménko výšky vůči skeneru v náhledu, galerii, RGB a filtrovaném PLY. Nekoriguje náklon. Původní `scan.ply` a `points.csv` zůstávají nezměněné. Když je zvolen Outdoor, barvy odpovídají výšce −3 až +9 m nebo vzdálenosti 0 až 9 m.
- **PLY · Outdoor** stáhne výsledek po zpracování. Při chybě nebo přerušení filtru zůstává původní PLY dostupné. Metadata uvádějí `filter_mode`, `flip_z`, `pass_counts`, `outdoor.supported_points` před průměrováním a `filtered_points` po něm.

**Starší sken** — Ve Studiu otevři sken z historie nebo původní `scan.ply` z disku. Vyber **Outdoor · shoda průjezdů**, nastav **Obrátit Z** podle bočního pohledu a klikni na **Uložit výběr PLY**. Stáhne se celá vybraná varianta XYZ v metrech, včetně bodů mimo výřez, bez barvy a kvality. Soubor na Pi se nemění. V režimu Složení má druhý sken vlastní přepínač Z.

Pokud Studio najde uložený Outdoor, použije ho přímo a zobrazí velikost buňky. Při otevření samotného původního PLY bez metadat používá pro výpočet Outdoor 10 mm. Přepočet vychází z původních souřadnic bez dodatečného zarovnání. U nových skenů v historii zná hranice průjezdů podle `pass_counts`. Ze starých či lokálních PLY je pouze odhaduje ze změn úhlu v pořadí měření. Přeskládané, sloučené nebo již filtrované PLY pro nový výpočet Outdoor nepoužívej. U hotového PLY stačí otevřít **Plná data** a případně obrátit Z. U samostatného souboru Studio nezná orientaci z metadat.

## Filtry a hustota

V záložce 3D pohled se nový sken otevře v plném rozlišení. Ostatní záložky při výběru nového skenu přednostně nastaví uložený filtr, pokud je dostupný. Pro plná data se použije barevný export se zarovnáním, pokud existuje, jinak původní PLY. Režim **4 filtry** ukazuje buňky 3, 5, 10 a 20 mm se stejnou kamerou. Každá obsahuje alespoň dvě měření, která se nahradí průměrem jejich souřadnic. Při shodě velikosti má přednost přímo uložený filtr. Ostatní velikosti počítá prohlížeč z plných dat. Přepočet z barevného exportu může kvůli zaokrouhlení XYZ na hranicích buněk mírně změnit počty. Lokální PLY se vždy považuje za vstup. Pro srovnání otevři plný soubor, ne dříve filtrovanou kopii.

**Hustota** počítá všechny body aktuálního výběru v políčkách projekce. Jas zvýrazňuje i slabě zastoupená místa. Velikost políček závisí na velikosti bodu, přiblížení a rozlišení displeje. Pro hustotu původních měření vyber plná data. Pro porovnání dvou různých pozic zachovej měřítko. Nejde o počet bodů na metr čtvereční.

## Automatické složení přes ICP

1. Otevři první detailní sken z historie nebo místní ASCII PLY v metrech. Zvol filtr a zkontroluj orientaci výšky v bočním pohledu. Tyrkysový sken určuje souřadnice celé mapy.
2. V záložce **Složení → Automaticky · ICP** přidej další skeny z historie nebo přes **+ PLY z disku**. Dodrž pořadí cesty. Celkem lze spojit dvě až šest stanovišť. Další skeny z historie používají přednostně uložený filtr, jinak plný export. Výjimkou je profil **Spojovací**, který pro ICP načítá původní `scan.ply`. U každé vrstvy zkontroluj **Obrátit Z**.
3. Klikni na **Spojit přes ICP**. Výpočet můžeš zrušit. Studio hledá hrubé natočení a posun, potom opakovaně zpřesňuje polohu pomocí nejbližších bodů v několika rozlišeních. Každý přijatý sken rozšíří vzorek mapy pro další stanoviště. Výpočet běží v prohlížeči. Kartu nech otevřenou.
4. Porovnej rohy, sloupky a hrany v půdorysu i z boku. Zaškrtávátko u názvu vrstvy určuje její viditelnost. Skryté vrstvy se neexportují. Pro zopakování výpočtu bez chybného stanoviště ho odeber křížkem a spusť ICP znovu. Změna vstupů zruší předchozí výsledek.
5. **Sloučené PLY** stáhne první sken a viditelné vrstvy bez volby **Jen pro zarovnání**. Tlačítko se objeví při alespoň dvou exportovatelných vrstvách. Náhled dalších skenů používá až 180 tisíc bodů na vrstvu. Export obsahuje všechny body vybraných zdrojů po použité filtraci, včetně bodů mimo výřez. Ukládá XYZ bez barev, duplicitní měření ponechá a původní záznamy nezmění.

**Ve svahu** vyrovnej základnu na každém místě. Výškový rozdíl stanovišť není potřeba měřit. ICP dopočítává posun XYZ i natočení kolem všech tří os. Hrubé hledání předpokládá přibližně svislou osu skeneru. U sousedních míst se snaž zachovat přes polovinu společného výhledu na pevné objekty. Samotný trávník, pohyblivé větve nebo pravidelný plot mohou vést k chybnému posunu.

**Spojovací sken** vlož mezi dva detailní skeny. Při přidání z historie má předvolenou volbu **Jen pro zarovnání**. U místního PLY ji zapni ručně. Sken zůstane v barevném náhledu a pomůže zarovnat následující stanoviště. Pokud chceš přidat jeho body do exportu, volbu zruš. Přepnutí nevyžaduje nový výpočet a nemění původní soubory. První stanoviště je vždy součástí výstupu.

Od verze 2.9 Studio pro závěrečné porovnání kandidátů používá až 120 000 bodů referenční mapy. Při hledání polohy zůstává pracovní vzorek menší.

**Shoda** vyjadřuje podíl vzorkovaných bodů nové vrstvy, které mají v dosavadní mapě souseda do 5 cm. RMS je kvadratický průměr vzdáleností těchto dvojic. Ani vysoká shoda nezaručuje správnou polohu. Pod 32 % shody, při méně než 50 odpovídajících bodech, chybějících prostorových detailech nebo blízkém skóre různých kandidátů Studio vrstvu vynechá. Zkus bližší mezistanoviště nebo ruční spojení. U delších tras se mohou chyby sčítat. Výsledek je relativní vůči prvnímu skenu, bez GPS.

## Ruční spojení dvou stanovišť

- V režimu **Složení → Ručně · 2** zvol druhý sken z historie nebo z disku. První je tyrkysový, druhý oranžový. Druhý se otevírá z uloženého filtru, pokud existuje.
- Začni půdorysem. Pokud mají starší a novější sken opačnou orientaci, můžeš před párováním zrcadlit druhý sken. Ověř to podle skutečné orientace dílny.
- Zvol **Spojit podle bodů**. Postupně označ stejné místo A v prvním a druhém skenu, potom místo B v prvním a druhém. Vol dva pevné, dobře rozlišitelné a vzdálené rohy ve stejné výšce v obou skenech. Při párování se zobrazuje vždy jeden zdroj v původních souřadnicích.
- Vypočítá se natočení okolo svislé osy a posun XYZ bez změny měřítka. Ke kontrole použij i třetí místo a boční pohled. Náklon základen se automaticky nekoriguje. Shoda vybraných dvojic nedokazuje přesnost celé mapy.
- Ručně dolaď stupně a centimetry. Nastavení dvojice z historie si pamatuje daný prohlížeč, pokud dovoluje místní úložiště. **Sloučené PLY** stáhne oba celé vybrané zdroje v souřadnicích prvního, včetně bodů mimo výřez. Export XYZ neobsahuje barvy ani informace o kvalitě. Nemění originály. Další stanoviště lze přidat otevřením sloučeného PLY.

## Provoz a testování

- Volba **Pokračovat i bez prohlížeče** je ve výchozím stavu zapnutá. Pokud ji vypneš, nech při skenování otevřenou kartu ovládání. Studio samo neprodlužuje oprávnění k pohybu. STOP potřebuje funkční spojení. Na nedůvěryhodné síti server bez hesla nezpřístupňuj.
- Server čte PLY po blocích a nabízí historii pouze ke čtení. Velké porovnání může přenést desítky až stovky MB. Výpočty filtrů a sestavení výsledného PLY běží v samostatných vláknech prohlížeče. Limit jednoho vstupu je osm milionů bodů. Na telefonu s omezenou pamětí preferuj uložený filtr.
- WebGL 2 používá lokální balíček Three.js 0.180.0 s licencí MIT v `web/studio/THREE-LICENSE.txt`. Bez WebGL se použije Canvas. Vývojáři mohou balíček obnovit příkazem `bash hanzscan/scripts/build-three.sh` v prostředí s npm a gzip.
- Z kořene repozitáře spusť `bash hanzscan/tests/run.sh`. Pro doplňkový test prohlížeče s nainstalovaným Python Playwright a Chromium spusť `python3 hanzscan/tests/studio_browser.py` a `python3 hanzscan/tests/icp_browser.py`. Cestu k vlastnímu Chromiu lze předat v proměnné `CHROMIUM`. Testuje lokální simulaci na náhodném portu bez přístupu ke GPIO.
