# HanzScan TEST — otočná mechanika pro 360 S9 z dostupných dílů

**Doporučení pro první stavbu:** starý disk použít jako pevnou vanu nebo montážní desku, pokud je dost tuhý. Na ní postavit **samostatně uloženou svislou osu** a pod ní nechat US-17HS4023 pohánět skener přes spojku 1:1. Na otočnou plošinu přijde S9 na bok. Pokud je kryt disku příliš malý nebo pruží, stejnou sestavu přišroubovat na překližku. Tvar podle skutečného disku; návrh není výrobní výkres ani fyzicky vyzkoušené uložení.

## Co hledat doma

| Máš doma | Použij na | Jak poznat, že to má cenu |
| --- | --- | --- |
| Starý 2,5″ nebo 3,5″ HDD, který už nepotřebuješ | Pevná spodní vana, případně plech na kryt | Vana se po přišroubování na základ nekroutí. Velikost disku není záruka místa pro motor a spojku. |
| Překližka nebo kus pevné desky, úhelník, šrouby a podložky | Široká podstava, motorový držák a L-držák S9 | Drží bez průhybu a viklání; hlavy šroubů nepřekážejí senzoru. |
| Rovná hladká ocelová osa a dvě stejná kuličková ložiska v uložení | Vedení otočné plošiny | Například dvě zachovalá skate ložiska 608 s odpovídající **hladkou** 8mm osou. Kontroluj vůli a chod; závit nesmí být ložiskovou plochou. |
| Dvě hřídelové objímky, vhodná spojka nebo zachovalý ozubený řemen s řemenicemi | Zajištění osy a přenos momentu | Změř oba průměry; neodhaduj hřídel motoru. Řemen použít jen s odpovídajícími řemenicemi a vypočteným převodem. |
| Pružný kabel, pásky, šrouby na dorazy a kousek gumy | Kabelová smyčka, měkké dorazy a protiskluz | Kabel se nesmí napínat ani dotýkat rotoru nebo řemenu. |

**Původní vřeteno HDD bych nedával pod S9 jako první volbu.** Řada disků používá [hydrodynamické uložení](https://www.nidec.com/en/value/technology/fdb/), takže plynulé zatočení prstem není doklad vhodnosti pro pomalé krokování, přerušovaný pohyb nebo boční zatížení. Pokud máš prokazatelně kuličkové, mechanicky upnutelné vřeteno bez patrné vůle, můžeš je zkusit s náhradním závažím, bez napájení jeho motoru; při drhnutí nebo kývání ho vyřaď. **Talíře disku nepoužívat jako nosnou desku, nevrtat je ani nelámat** (mohou mít křehký substrát). Pracuj s odpojeným vyřazeným diskem; na desky a úhelníky použij jen pevné části a odjehli hrany.

## Sestava A — nosná osa a motor pod ní

```text
BOK, není v měřítku                   OSA Z
                                        │
  S9 na boku ── montáž za pevné body    │  optický střed co nejblíž ose
        └── L-držák ─────────────── otočná plošina
                                   objímka/uložení váhy
  pevný tuhý můstek ─────────────── horní ložisko
                                        │  hladká svislá hřídel
  pevný tuhý můstek ─────────────── dolní ložisko
                                        │
                                   pružná spojka 1:1
                                        │
  vana HDD nebo deska ──────────── US-17HS4023 na držáku
  široká deska / stativ ─────────── celý nosný rám
```

- Dvě ložiska patří do jednoho tuhého rámu nad sebou, pro první maketu zkus rozestup přibližně **30–50 mm**, podle vlastních dílů. Vyrovnat souosost bez násilí. První velikost stolní podstavy cca **180 × 160 mm**, až po přeměření; pokud se při vychýlení kývá, rozšířit nebo přichytit ke stolu. Motor se o hmotnost ani o radiální sílu ložiskové osy neopírá.
- Plošinu a osu spoj tak, aby se nemohla zvednout, vrtět ani protočit. Tíhu převeď přes opěrný límec/podložku do nosného uložení; kuličkové ložisko používej axiálně jen v doložené únosnosti, jinak přidej vhodné opěrné ložisko. Spojka pouze přenáší otáčení, nedrží plošinu a nesmí zakrývat značku pro kontrolu prokluzu. Před nasazením S9 ověř chod s neškodným závažím přibližně stejné hmotnosti a výšky.
- Použij krátký tuhý L-držák s podélnými otvory. Otvory kresli až přeměříš pevné závity S9 a ověříš bezpečnou délku šroubů. Optický střed je u měřicí hlavy, **ne nutně střed plastu**. Paprsek má v klidu opisovat svislou rovinu, svislá osa jí otáčí. Rozlož držák a kabel tak, aby nezakrývaly zbytek roviny; nevyhnutelný stín od podstavy poznamenej. Ověř, že konkrétní S9 na boku běží stabilně, než ho osadíš napevno.
- Baterii, vypínač i zbytek těžší elektroniky nech na pevné části. Smyčku odlehči na pevném i otočném konci poblíž osy, bez ostrého ohybu, mimo optiku a pohon. Označ 0° a +180° a použij fyzické dorazy **mimo** pracovní rozsah, ale **před** napnutím kabelu. S dorazy nezkoušej náraz motoru. Pokud je chceš doplnit o koncové spínače, samostatně ověř jejich funkci; stávající firmware je nepoužívá k automatickému homingu.

## Sestava B — nízká plošina a motor vedle

Pokud pod osou není výška, stejnou plošinu může nést malá tuhá otoč z domácích zásob, třeba použitelné ložisko otočného stojánku. Prověř vůli pod zatížením; měkká kuchyňská točna s výrazným vikláním je jen maketa. Na samostatně uloženou osu dej velkou ozubenou řemenici, krokový motor vedle na držák s drážkami pro seřízení. Zakryj místa, kde řemen nabíhá na řemenici; napnutí jen takové, aby nepřeskakoval a nehýbal osou. Gumová páska nebo pohon třením jsou vhodné nanejvýš pro ruční maketu, protože prokluz se v datech tváří jako správný úhel.

Příklad, **ne nastavení motoru naslepo**: pokud je US-17HS4023 skutečně 200 kroků/otáčku a driver má nastaveno 1/16, přímá osa potřebuje 3200 impulzů na 360°; 20 zubů na motoru a 60 na ose vyžaduje 9600. Obě varianty ověř na značkách, ne jen v konfiguraci. Začni 1:1, pokud se sestava hýbe lehce a drží krok.

## Montáž a ověření než vznikne první 3D mračno

1. **Přeměř:** montážní rozteče a hloubku závitů S9; vzdálenost optiky od jeho montážní plochy; délku/průměr obou hřídelí; místo v základně; hmotnost otočné části. Ověř, že držák a kabel mají volno i v krajích.
2. **Bez napájení motoru:** rukou pomalu projeď zamýšlený rozsah včetně rezervy. Na plošinu dej pravítko nebo špejli a sleduj výkyv u pevné rysky. Polož na ni zkušební závaží a ověř, že se při změnách polohy nehoupe a držák nepruží. Jestli se zasekává nebo chybí bezpečná vůle kabelu, nejezdi motorem.
3. **Motorový test nejprve 0–10°:** se stativem upevněným, nasazeným krytem dostupných pohyblivých částí a fyzickým vypínačem VMOT po ruce. Opakovaně porovnej skutečnou rysku se zadáním a ruční nulou. Papírový úhloměr pomůže odhalit prokluz i špatný převod; pro odhad 0,5° použij značku zhruba 100 mm od osy (posun asi 0,87 mm).
4. **První data:** zkus krátký 3D scan dvou známých rovných ploch, třeba stěny a podlahy. Pokud jedna stěna vychází jako vějíř z více pruhů, nejdřív ověř osu, vůli, skutečný krok a polohu optického středu. Až potom otevři rozsah po etapách a přejdi ke 180°. Měřený posun středu vůči ose zadej podle [geometrie](MECHANICS.md). Ruční nulu nastavuj s vypnutým VMOT.
5. Plný rozsah, skutečná přesnost a bateriový provoz jsou samostatná ověření. Použij stávající [bezpečný první start](COMMISSIONING.md) a [napájecí návrh](POWER_4S.md); tento dokument nemění firmware, zapojení ani nastavení.

**Začal bych s tím, co máš nejblíž: vana disku přišroubovaná k desce, krátký L-držák a samostatná osa.** Když doma nenajdeš spolehlivá ložiska, udělej nejprve ruční maketu držáku z desky a úhelníku a ověř optiku; nevyměňuj ověřené uložení za neznámé kvůli tvaru skříně.
