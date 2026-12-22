# Terénní test 360 S9 – 22. prosince 2026

**Závěr:** S9 je vhodný kandidát pro HanzScan. Ve větším prostoru
zaznamenal vzdálenost alespoň 8 m v každé z 311 úplných otáček, včetně
opakování v témže 2° úhlovém sektoru. Maximum je **8,922 m**. Nejde o
certifikovaný maximální dosah ani absolutní přesnost: vzdálenosti
nebyly nezávisle kalibrovány, neznáme přesné polohy, odrazivost
ani světelné podmínky cílů. Žádné měření >=9 m v těchto záznamech.

## 1. Vstupy a metodika

- S9, 5 V, RPi 3B+ + CP2102, příjem 115200 baud / 8N1.
- `s9.bin`: referenční záznam v menším prostoru, požadovaných 10 s.
- `s9-outdoor.bin`: venkovní test, požadovaných 60 s.
- `s9-large.bin`: druhý S9 test ve větším prostoru, požadovaných 60 s.
- Všechny rámce 36 B, 8 bodů, kontrolní součet podle
  [dekódovaného protokolu](LIDAR_COMPARISON.md).
- Úhel a vzdálenost jsou dekódované hodnoty. Neplatný návrat 0x8000
  zachovává informaci o úhlu a neexportuje bod. Raw kvalita 0 **není**
  automaticky neplatný návrat; její fyzikální interpretaci neznáme.
- Úplná otáčka končí průchodem 360° → 0°, první a poslední neúplné
  otáčky se nepočítají do metrik na otáčku. Všechny úplné rámce včetně
  jejich krajních úseků používáme pro počet měření a globální histogram.
- Procenta návratů jsou podílem dekódovaných vzdáleností bez sentinelů
  vůči emitovaným měřením, ne odhadem detekce všech skutečných objektů.
- Čas je žádaná délka odposlechu, ne přesně změřený čas senzoru;
  metriky za sekundu tedy orientační. Kvantily: lineární interpolace
  mezi seřazenými hodnotami, včetně krajních bodů.
- Surová data, přesné souřadnice, orientace a vykreslené půdorysy
  zůstávají u uživatele. V Gitu jsou jen odvozené agregované výsledky
  a SHA-256 pro reprodukci na konkrétních souborech.

## 2. Integrita UART a mechanika

| Metrika | Uvnitř (10 s) | Venku (60 s) | Větší prostor (60 s) |
|---|---:|---:|---:|
| Bajty | 93 696 | 562 944 | 563 200 |
| Úplné rámce | 2 602 | 15 636 | 15 644 |
| Odmítnuté hlavičky / kontrolní součty | 0 | 0 | 0 |
| Mezery mezi sousedními platnými rámci | 36 B vždy | 36 B vždy | 36 B vždy |
| Úplné otáčky | 51 | 311 | 311 |
| Průměr RPM (raw/64) | 312,20 | 312,28 | 312,29 |
| Rozsah RPM | 309,89–313,91 | 309,52–314,89 | 308,70–314,97 |
| Směr. odchylka RPM | 0,91 | 0,98 | 1,10 |
| Měření/s (včetně sentinelů) | 2 082 | 2 085 | 2 086 |
| Medián vzorků / celá otáčka | 401 | 401 | 401 |
| Medián kroku mezi body v rámci | 0,897° | 0,897° | 0,897° |

Celkem dvě venkovní nahrávky: 31 280 validovaných rámců, 250 240
měření, 0 odmítnutých rámců. Žádná mezera mezi kompletními rámci.
Na začátku/konci mohou být několik bajtů z částečného rámce;
outdoor 23/25, large 0/16. Jde o normální ořez časového okna.
Sousední počáteční úhly se posouvaly o cca 7,19° (venkovní min–max
6,95–7,44°), což je konzistentní s pravidelným snímáním.
Z toho nelze dokázat spolehlivost všech budoucích zachycení či
nezávislou přesnost otáček mechanickým tachometrem.

C++ dekodér firmware přehrál oba nové soubory se stejnými počty
rámců, měření, návratů a maximálními vzdálenostmi jako Python.
Při odebírání pouze celých otáček (simulace opakovaného armování)
nepřetekl buffer 1024 bodů. Nebyl proveden fyzický test XIAO.

## 3. Výsledky vzdáleností a návratů

| Metrika | Uvnitř | Venku | Větší prostor |
|---|---:|---:|---:|
| Celkem měření | 20 816 | 125 088 | 125 152 |
| Dekódované návraty | 15 165 | 86 635 | 40 042 |
| Návraty ze všech měření | 72,85 % | 69,26 % | 31,99 % |
| Žádný návrat (0x8000) | 5 651 | 38 453 | 85 110 |
| Návraty/s (v časovém okně) | 1 517 | 1 444 | 667 |
| Medián návratů / celá otáčka | 292 | 278 | 128 |
| Nejbližší pozorovaná vzdálenost | 0,217 m | 0,205 m | 0,205 m |
| Medián vzdálenosti z návratů | 0,385 m | 1,898 m | 4,319 m |
| P95 vzdálenosti z návratů | 2,367 m | 4,833 m | 6,152 m |
| P99 vzdálenosti z návratů | 2,637 m | 5,334 m | 8,478 m |
| Maximální zaznamenaná vzdálenost | 2,672 m | 8,665 m | **8,922 m** |

V otevřenějším prostoru je podíl návratů nižší, zatímco motor
i komunikace měly prakticky stejný výkon. Všechny chybějící hodnoty
mají přesně sentinel 0x8000. Nižší pokrytí tedy není důkaz UART
výpadků; může odpovídat volnému prostoru, vzdáleným, slabě odrazivým,
šikmým nebo nevhodně osvětleným objektům.

### Histogram návratů bez sentinelů

| Vzdálenost (m, dolní hranice včetně) | Uvnitř | Venku | Větší prostor |
|---|---:|---:|---:|
| 0–1 | 10 635 | 26 524 | 9 849 |
| 1–2 | 1 314 | 19 350 | 0 |
| 2–3 | 3 216 | 18 725 | 2 135 |
| 3–4 | 0 | 10 707 | 4 063 |
| 4–5 | 0 | 9 278 | 18 102 |
| 5–6 | 0 | 1 643 | 3 394 |
| 6–7 | 0 | 330 | 1 352 |
| 7–8 | 0 | 27 | 339 |
| 8–9 | 0 | 51 | 808 |
| >=9 | 0 | 0 | 0 |

## 4. Opakování vzdálených odrazů

Prahy jsou „alespoň X metrů“. Počet bodů je z úplných rámců,
podíl otáček je jen z 311 kompletních otáček (bez krajních úseků).
Jednotlivý návrat nemusí být správný; opakování ve více otáčkách
a přibližně stejné rovině/směru je silnější důkaz.

| Práh | Venku: počet bodů | Venku: otáčky s návratem | Větší prostor: počet bodů | Větší prostor: otáčky s návratem |
|---|---:|---:|---:|---:|
| 3 m | 22 036 | 311/311 (100 %) | 28 058 | 311/311 (100 %) |
| 5 m | 2 051 | 311/311 (100 %) | 5 893 | 311/311 (100 %) |
| 6 m | 408 | 272/311 (87,5 %) | 2 499 | 311/311 (100 %) |
| 7 m | 78 | 70/311 (22,5 %) | 1 147 | 311/311 (100 %) |
| 8 m | 51 | 45/311 (14,5 %) | 808 | 311/311 (100 %) |
| 8,5 m | 10 | 10/311 (3,2 %) | 336 | 229/311 (73,6 %) |
| 9 m | 0 | 0/311 | 0 | 0/311 |

Ve větším prostoru byl alespoň jeden návrat >=8 m ve stejném
2° sektoru v každé z 311 kompletních otáček; 166 otáček mělo
nejméně 3 návraty >=8 m (celkově 804 přes všechny celé otáčky).
>=8,5 m má nejsilnější 2° sektor 137 opakujících se otáček z 311.
To není závislé na jednom náhodném maximu, ale stále neprokazuje
správnost skutečné vzdálenosti ani identitu měřeného objektu.
Ve venkovním skenu byl alespoň jeden návrat >=8 m ve stejném
2° sektoru v 37 z 311 otáček; nejméně tři takové návraty
v jedné otáčce nebyly pozorovány.

| Maximální návrat v každé úplné otáčce | Uvnitř | Venku | Větší prostor |
|---|---:|---:|---:|
| Nejmenší z maxim | 2,650 m | 5,937 m | 8,337 m |
| P10 maxim | 2,652 m | 5,995 m | 8,459 m |
| Medián maxim | 2,657 m | 6,037 m | 8,559 m |
| P90 maxim | 2,665 m | 8,035 m | 8,706 m |
| Největší maximum | 2,672 m | 8,665 m | 8,922 m |

P10 maxim lze číst jako „cca 90 % úplných otáček mělo největší
návrat alespoň poblíž této vzdálenosti“. Nejde o pravděpodobnost
detekce uměle umístěného kalibračního objektu.

### Raw kvalita 0: nesmí být tvrdý filtr

Podíl raw kvality 0 mezi dekódovanými návraty:
uvnitř 3,34 %, venku 33,93 %, větší prostor 74,29 %.
Všechny návraty >=5 m v obou terénních záznamech mají raw kvalitu 0.
Přesto se opakují a procházejí checksumem; fyzikální platnost
a význam kvality ještě neznáme. Nezahazovat všechny body s 0:
přišli bychom v tomto testu o všechna měření >=5 m.
Kvalitu zachovat jako atribut, případně hodnotit i opakovatelnost,
kontext sousedních bodů a porovnání s referenční vzdáleností.
Nepoužívat stejnou absolutní prahovou hodnotu kvality jako ETA.

## 5. Pokrytí a opakovatelnost

Úhlové pokrytí je počet z 360 jednoustupňových intervalů, ve kterých
se objevil návrat; pravidelné pokrytí znamená návrat v daném
intervalu při >=80 % úplných otáček. Všechny směry byly snímány,
i když ne ze všech přišel odraz.

| Metrika | Uvnitř | Venku | Větší prostor |
|---|---:|---:|---:|
| Intervaly 1° s alespoň jedním návratem | 299 | 324 | 212 |
| Intervaly 1° s návratem v >=80 % otáček | 251 | 212 | 74 |

Pro opakovatelnost vezmeme medián vzdáleností v každém 1° intervalu
každé úplné otáčky, pro intervaly s návratem v >=80 % otáček
spočítáme medián absolutní odchylky (MAD) z mediánu vzdáleností
mezi otáčkami. Číslo v tabulce je medián MAD přes intervaly
v příslušném pásmu. V závorce počet intervalů.

| Medián vzdálenosti intervalu | Uvnitř MAD | Venku MAD | Větší prostor MAD |
|---|---:|---:|---:|
| <2 m | 1 mm (196) | 2 mm (108) | 1,75 mm (15) |
| 2–5 m | 3 mm (55) | 9 mm (100) | 15 mm (52) |
| 5–8 m | — | 19 mm (4) | 24 mm (5) |
| >=8 m | — | — | 57,25 mm (2) |

To je **rozptyl opakování, nikoli absolutní přesnost**. Měření
v jednoustupňovém intervalu nemusí mířit na totožné místo na
povrchu, mění se i úhel a okolí. Dva intervaly na hraně dosahu
nejsou reprezentativní statistika. Neznáme skutečné referenční
vzdálenosti, kalibraci a pohyb skeneru.

Podíl návratů ve čtyřech stejně dlouhých blocích podle počtu otáček:
venku 68,98 / 69,46 / 69,37 / 69,28 %;
větší prostor 32,53 / 32,07 / 31,84 / 31,63 %.
Medián vzdáleností ve čtvrtinách se měnil v outdoor o 4 mm
a large o 10 mm; nevypadá na velkou změnu scény, ale
z těchto agregátů nelze prokázat stacionární orientaci.
Maxima large se opakují ve všech blocích (8,754 až 8,922 m).

## 6. Doporučení pro HanzScan

- Ponechat **360 S9** jako výchozí. Dosud ověřen hustší úhlový krok
  (~0,9°) než ETA (1,62°) a opakované vzdálené návraty v terénu.
  Nemáme však srovnatelnou venkovní nahrávku ETA, takže tvrzení, že
  S9 má větší fyzický dosah než ETA, není prokázané.
- Pro plánování počítat s běžnějším pracovním pásmem 0,3–6 m,
  6–8 m zkoušet u skutečných cílů a až k ~9 m brát jako
  pozorovanou horní oblast, ne garantovaný dosah. Větší vzdálenosti
  mohou vyžadovat více stanovišť nebo jiný senzor.
- Při 91 rovinách (180°/2°) a jedné otáčce v každé přibližně
  36 500 emitovaných měření; extrapolace typických nenulových
  návratů podle scény: indoor ~26 600, outdoor ~25 300,
  velký prostor ~11 600. V 3D se scéna při naklápění mění,
  takže výsledky jsou ilustrační, nikoli příslib hustoty.
- Geometrický rozestup bodů na oblouku při 8 m: přibližně
  12,5 cm pro krok LiDARu 0,9°; 28 cm pro druhou osu 2°.
  Doporučený pozdější režim „detail“: krok druhé osy 1° (~14 cm
  při 8 m, 181 řezů). Horizontální bodový krok určuje fyzický
  LiDAR, jemnější druhá osa ho sama nezmění.
- Pro hranu dosahu zvážit opakování 2–3 otáček v jednom řezu
  a agregaci podle úhlu/mediánu/opakovaného návratu. Při 312 rpm
  jedna otáčka ~192 ms, tři ~577 ms; +~35 s při 91 polohách
  oproti jednomu zachycenému oběhu (bez dalších čekání).
  Neslévat bez omezení všechny raw body do existujícího bufferu
  1024: 3 × ~401 vzorků může limit překročit. Nezískané sektory
  vedeme jako **neznámé**, ne nulovou vzdálenost či volný prostor.
  Nenastavovat minimum raw kvality >0.
- Další ověření: nehybný LiDAR; známé referenční povrchy
  1/2/3/5/6/8/9/10 m (a srovnání s mechanickým měřením),
  různé odrazivosti a denní světlo, opakování na boku, úbytek
  napětí a odběr. Teprve poté tvrdit přesnost a vymezit dosah.
- Vývoj další 3D etapy: kalibrace nul, pivot offsetu, test
  kroku motoru, opakovatelné spojování skenů z více stanovišť,
  a později kalibrovaná registrace s kamerou; nyní test byl 2D
  bez krokového motoru a bez XIAO.

Doporučení zde nemění dosavadní firmware ani bezpečnostní zámek pohybu.

## 7. Reprodukce

Z kořene repozitáře, s původními capture soubory lokálně:

```bash
python3 hanzscan/tools/analyze_s9.py \
  --capture indoor captures/s9.bin 10 \
  --capture outdoor captures/s9-outdoor.bin 60 \
  --capture large captures/s9-large.bin 60 \
  --json /tmp/s9-field-summary.json

g++ -std=c++17 -Ihanzscan/include hanzscan/tests/replay_captures.cpp -o /tmp/hanzscan-replay
/tmp/hanzscan-replay captures/eta.bin captures/s9.bin captures/s9-outdoor.bin captures/s9-large.bin
bash hanzscan/tests/run.sh
```

Agregovaný strojově čitelný výsledek:
[analysis/s9-field-summary.json](analysis/s9-field-summary.json).
