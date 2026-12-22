# Mechanika – návrh 2osého skeneru

V1 navazuje na stacionární 3D režim repozitáře, ale místo naklápění rukou
používá pomalou svislou otočnou základnu. Originální skenovací mechaniku
LiDARu nesměňovat s druhou osou. Skener stojí na pevném stativu.

```mermaid
flowchart TB
  L["360 S9 LiDAR namontovaný na bok: paprsky ve svislé rovině"] --> B["Pohyblivý L-držák + volitelný MPU"]
  B --> C["Svislá osa + ložisko: co nejblíže optickému středu"]
  C --> D["Přímá spojka → US-17HS4023 na pevné základně"]
  D --> E["Pevná podstava / stativ"]
```

- LiDAR musí být namontován na bok tak, aby 360° skenoval od země
  přes strop/oblohu až k zemi. Svislá druhá osa postupně natáčí celou
  tuto rovinu o 180°. Ideálně prochází skutečným optickým středem.
- Uchycení používej za pevné montážní body, ne za rotující hlavu.
  Držák nesmí blokovat paprsky. Kabely nesmějí zachytit rotující části.
- Doporučený stativ/samonosné ložisko nese hmotnost; motor nepoužívat
  jako jediné mechanické ložisko. Převod bez velké vůle, spojka bez
  prokluzu. Předem ověř, že LiDAR snese provoz na boku.
- Pro US-17HS4023 navrhujeme uchycení NEMA17; před výrobou
  přeměř čelo, montážní rozteč, hřídel a délku. Přímý převod 1:1
  je výchozí. Kandidátní přídržný moment 0,14 N·m není ověřená
  dynamická únosnost. Hlava musí být vyvážená, na vlastním ložisku;
  nutný praktický test bez ztracených kroků. Při nedostatku momentu
  použít převod a přepočítat kroky/otáčku.
- Vyznač fyzickou nulu a 180° (první test pouze 0–10°). NC spínače
  a mechanické dorazy umísti těsně mimo plánovaný rozsah, s rezervou
  před poškozením kabelů. V1 nemá automatický homing/return, před každým
  skenem se při odpojeném VMOT nastaví nula ručně.
- Kabelová smyčka musí bezpečně povolit plný rozsah i rezervu.
  Není potřeba nekonečná otočka ani slip ring. Nepřekroč 180°
  softwarový rozsah. Kryt a rozměry přizpůsob skutečné jednotce a motoru;
  CAD a STL nelze finálně okótovat bez rozměrů uchycení.

## Výpočet

LiDARová rovina obsahuje vodorovný radiální a svislý směr.
Označ d vzdálenost v metrech, θ úhel LiDARu po kalibraci,
ψ skutečný úhel druhé osy (odvozený z absolutního počtu kroků).
Korekcemi p_r, p_t, p_z se vyrovná změřený posun centra LiDARu od pivotu:

- r = d cos(θ) + p_r
- x = r cos(ψ) − p_t sin(ψ)
- y = r sin(ψ) + p_t cos(ψ)
- z = d sin(θ) + p_z

Každý bod nese původní intenzitu 0–255. Geometrie se provádí v
prohlížeči. 180° svislých rovin pokrývá teoreticky celý prostor,
ale stínění hlavou a mechanikou, dosah a odrazivost zanechají díry.
Není to 3D mesh ani fotografie. PLY je bodové mračno.

## Kalibrace

- Označ fyzickou nulu yaw, změř kroky na 360° výstupní osy z motoru,
  mikrostepů a případného převodu; nehýbej kabely přes jejich rozsah.
  Pokud US-17HS4023 potvrdí 200 kroků/otáčku, při 1/16 a
  přímém převodu = 3200; hodnotu ověř na skutečném motoru. Kalibruj na známém úhlu.
- `SCAN_DIR_HIGH` určuje směr kladného ψ. Ověř v krátkém testu.
- `SCAN_THETA_ZERO_DEG` a `SCAN_THETA_SIGN`: se svislou hlavou
  zkus měření k jedné známé vodorovné stěně a k podlaze. Nastav
  nulový paprsek tak, aby mířil radiálně; z má růst vzhůru.
- Změř offset středu LiDARu od fyzické osy v metrech a zadej
  `SCAN_PIVOT_RADIAL_M`, `SCAN_PIVOT_TANGENTIAL_M`,
  `SCAN_PIVOT_VERTICAL_M`. Bez měření je nula pouze předpoklad.
- Pro kontrolu rozsahu a přesnosti měř známé vzdálenosti 1/2/3/5 m
  v interiéru a venku, zaznamenej počet nenulových bodů a odchylku.
  Za slunce se kvalita může změnit. Skutečný dosah ETA ani S9 zatím
  neznáme. Neuváděj deklarovaný dosah jiného modelu jako výsledek.

Pro 180°/2° vzniká 91 řezů. S9 v aktuálním 10s odposlechu
312 rpm, cca 2082 měření/s a 401 měření/otáčku (včetně neplatných),
ETA 610 rpm a 223 měření/otáčku. S9 tedy 91 × ~401 = 36,5 tis.
teoretických měření na scan při jedné otáčce na polohu; v pozorované
scéně přibližně 26,6 tis. vrácených vzdáleností. Počet bodů a dosah
venku i fyzická přesnost čekají na ověření; opakování otáček a menší
krok lze řešit po kalibraci.
