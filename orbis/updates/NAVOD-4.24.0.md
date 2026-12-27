# ORBIS 3D Studio 4.24 | První sken krok za krokem

Na domácí síti otevři dashboard HUB2 → LiDAR → 3D Studio. Přihlas se stejně jako do dashboardu. PLY ani HTML nemusíš stahovat. Na notebooku stačí prohlížeč. MSI potřebuješ pro nový výpočet na RTX.

## 1. Vyber sken a zdroj bodů

V horní liště vyber podle data a konce ID správný sken. Druhý seznam přepíná zdroj bodů.

| Volba | K čemu je |
| --- | --- |
| Originál · všechny průjezdy | Kontrola zaznamenaných bodů. Přenos velkého souboru může trvat. |
| Compute | Dříve uložený výsledek z MSI, pokud k němu má dashboard přístup. |
| ORBIS 4.22 | Výsledek zpracování celého dokončeného skenu. Číslo označuje způsob zpracování. |
| Přerušeno · ORBIS 4.24 | Zpracovaná část přerušeného skenu. 25 / 50 znamená 25 dokončených otáček z 50 plánovaných. |

Přepnutí zdroje zavře neuložený výběr a měření. Pokud je vidět jen originál, dashboard zatím nenabízí zpracovanou verzi. V nabídce **Ovládání a zpracování** najdeš podrobnosti.

## 2. Rozhlédni se

- Tažením otáčíš, kolečkem přibližuješ, Shift + tažení posouvá obraz.
- Začni v **Body → Šikmo**. Zapni **Hloubka · EDL** pro zvýraznění hran. Posuvník **Bod** mění velikost kreslených bodů.
- **Shora** ukáže půdorys. Pro návrat zkus **Obnovit**. Pokud jsi ořízl data, použij **Zpět**.
- Zkontroluj orientaci podle známých dveří nebo stromu. **Obrátit Z** převrátí výšku. Záměnu levé a pravé strany tím neopravíš.

## 3. Chata – jak se podívat dovnitř a změřit místnost

1. Vyber **Body → Shora**. Stahuj **Řez** ze 100 % po malých krocích, až zmizí strop a uvidíš stěny. Přepni na **Šikmo** a zkontroluj výšku řezu.
2. **Výřez** → táhni obdélník okolo jedné místnosti. Pohled otoč a ověř, co uvnitř zůstalo. Přes **Uložit výřez** si oblast pojmenuj. K návratu slouží **Moje výřezy**.
3. **Měření → Délka** → klikni na dva viditelné body. Omyl oprav přes **Vrátit bod**.
4. Je-li sken nakloněný, v **Rovina podlahy** označ tři vzdálené body stejné rovné podlahy mimo jednu přímku a potvrď **Použít rovinu**.
5. Pro objem nejprve zpřístupni strop posuvníkem **Řez**, změř **Výšku** od podlahy ke stropu. V **Půdorys** klikej na rohy po obvodu bez opakování prvního. Objem je odhad pro konstantní výšku.

## 4. Zahrada – terén a jeden strom

1. Vyber zpracovanou variantu přerušeného skenu. V **Body → Z boku** ověř, že zem je dole. Začni bez filtru.
2. Zkus **Šum → Jemný** a pak **Jen vyřazené**. Mizí-li větvičky nebo drátěný plot, vrať **Bez filtru**. Před další prací opusť zobrazení vyřazených bodů.
3. **Terén → Shora**. Zkus buňku **10 cm** a vrstevnice **25 cm**. V řídkých místech zkus buňku **25 cm**. Pod keři může být nejnižší viditelný povrch stále nad zemí. Vrstevnice jsou jen pro náhled.
4. Vrať **Body → Shora**, přes **Výřez** označ strom i s malým okolím. Z boku ověř, zda výřez neobsahuje i další předmět.
5. **Objekty → Automaticky**, začni buňkou **5 cm**. Když se kmen spojí s plotem, zkus **Přísněji** nebo **2,5 cm**. Rozpadá-li se na části, zkus **10 cm**. Vyber skupinu a prohlédni ji ze stran.
6. **Rozpoznat · RTX** potřebuje připojenou službu ORBIS AI na MSI. Výsledek je návrh. Kmen a sloup mohou vypadat podobně.
7. Pro body vybrané skupiny použij **Export PLY** ještě před změnou režimu. Pro náhled sítě použij **Povrchy** nad výřezem. Zkus nejprve bez doplňování mezer. Pokud síť přemosťuje mezery mezi větvemi, sniž **Max. hrana**. Pro Blender zkus **Model · GLB**.

## 5. Jak přenést přerušený sken

Na MSI otevři Git Bash. V následujícím příkladu zadej na výzvu ID složky ze skeneru. Musí existovat uzavřený scan.ply a metadata.json se stavem error nebo stopped. Nepoužívej pro běžící měření.

```bash
read -r -p "ID přerušeného skenu: " sid && [[ $sid =~ ^[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}$ ]] && curl -fsSL --retry 3 "https://raw.githubusercontent.com/H0nz4k/lidartest/orbis-1.2.0/orbis/updates/update.sh?t=$(date +%s)" -o ~/orbis-update.sh && ORBIS_HUB_ONLY=1 ORBIS_SCANNER=off ORBIS_PARTIAL_SCAN="$sid" bash ~/orbis-update.sh hanz@HUB2.local
```

HUB2 může při instalaci vyžádat heslo a krátce restartovat dashboard. Skener se jen čte. Po **HUB2 potvrzeno** obnov archiv přes Ctrl+F5 a vyber sken podle konce ID. Značka Přerušeno zůstává i po úspěšném výpočtu. Chybějící otáčky se nedopočítávají. Pokud potvrzení chybí, zkontroluj na MSI `tail -n 20 ~/ORBIS-AI/update.log`.
