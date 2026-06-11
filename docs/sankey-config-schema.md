# Sankey-config — schema & spec

Eén config per project beschrijft volledig hoe het Sankey-diagram eruitziet en welke meters het voedt. Nieuwe projecten = nieuwe config; geen code-aanpassing. De config wordt later als rij in Supabase bewaard; tijdens ontwikkeling als JSON-bestand. Volledig ingevuld voorbeeld: `config/plein-publiek.json`.

## Topniveau

| Veld | Betekenis |
|---|---|
| `project` | unieke sleutel (kebab-case), bv. `plein-publiek` |
| `naam` | weergavenaam in de projectkeuze |
| `layout.scale` | `"auto"` — grootste node vult de hoogte, banen schalen mee per view |
| `layout.gap` | minimale verticale ruimte (px) tussen balken in dezelfde kolom |
| `meters` | register: meter-id → DataMiner-parameters |
| `valves` | register: kraan-id → DataMiner-parameter + mogelijke standen |
| `diagrams.hvac` / `diagrams.elek` | de twee aparte Sankey's, kiesbaar via de HVAC/ELEK-knop |

## Meters

Elke meter levert zowel vermogen (kW, voor LIVE) als cumulatieve energie (kWh, voor DAG/MAAND/JAAR/ALL). Het register koppelt één id aan beide DataMiner-parameters:

```json
"C.H.01": { "naam": "Caloriemeter ASHP", "kW": "DM.<param>", "kWh": "DM.<param>" }
```

De pagina kiest automatisch het juiste register op basis van de gekozen view. Voor de energievensters wordt het verschil van cumulatieve standen gebruikt (eindstand − beginstand van de periode).

## Valves (driewegkranen)

```json
"MV.HTLT.GSHP1": { "naam": "Changeover GSHP 1", "state": "DM.<param>", "values": ["HT","LT"] }
```

De stand wordt mee uit DataMiner gehaald en is bruikbaar in formules via `state('id')`.

## Nodes (de zwarte balkjes)

| Veld | Verplicht | Betekenis |
|---|---|---|
| `id` | ja | unieke sleutel binnen het diagram |
| `naam` | ja | **korte** naam (staat verticaal in de balk; buiten in zwart als ze niet past) |
| `type` | ja | `bron` · `net` · `wp` · `buffer` · `afgifte` · `afnemer` |
| `x` | ja | kolompositie in px (links→rechts) |
| `y` | ja | verticaal anker in px |
| `group` | nee | tag voor Simplified-modus (zie onder) |
| `showLoss` | nee | `true` = teken automatische grijze verliesbaan bij deze node |
| `koel` | nee | `true` = koel-afgifte (LIVE toont negatief kW) |

**Hoogte en positie.** De balkhoogte komt altijd uit de data (= doorzet) en herschaalt per view zodat de grootste node de hoogte vult. `x`/`y` zijn enkel ankers: een packer plaatst de balken op hun ankerhoogte, lost overlap op en behoudt de volgorde. Daardoor blijft het beeld netjes, ook wanneer balken van grootte veranderen tussen LIVE-verversingen of tussen vensters. De bewerkersmodus past `x` (vrij) en de volgorde (via `y`) aan.

## Flows (de energiebanen)

| Veld | Betekenis |
|---|---|
| `id` | unieke sleutel |
| `from` / `to` | node-id's; richting bepaalt de baanrichting |
| `type` | `bron` · `elek` · `warm` · `koel` · `afname` (kleur volgt hieruit) |
| `src` | bronwaarde: `{ "meter": "id" }` of `{ "formula": "..." }` |

Koeling loopt van een afgifte-node naar een bron-node (rechts→links); de pagina tekent die automatisch omgekeerd en in LIVE met min-teken.

### Bronwaarde — meter of formule

Kortste vorm, één meter:
```json
"src": { "meter": "C.H.01" }
```

Berekende waarde — formule met functies `meter('id')`, `state('id')` en gewone rekenkunde + ternair (`?:`):

```json
"src": { "formula": "meter('C.H.02') - meter('C.S.01')" }
```

Kraanstand-afhankelijke splitsing (een WP die HT óf LT maakt):
```json
{ "id": "gshp1_htb", "from": "GSHP1", "to": "HTB", "type": "warm",
  "src": { "formula": "state('MV.HTLT.GSHP1')=='HT' ? meter('C.14.01-2') : 0" } },
{ "id": "gshp1_ltb", "from": "GSHP1", "to": "LTB", "type": "warm",
  "src": { "formula": "state('MV.HTLT.GSHP1')=='LT' ? meter('C.14.01-2') : 0" } }
```

## Nieuwe elementen toevoegen

Alles is config, geen code:

- **Extra warmtepomp** → extra `node` (type `wp`) + zijn instroom-flows (bron + elek) + uitstroom naar buffer.
- **HTR** (haalt energie uit de WP en geeft die aan de HT-buffer, naast de standaard caloriemeter) → gewoon een extra `warm`-flow van de WP naar `HTB` met eigen meter/formule. Voorbeeld in de config: `htr_ashp_htb`.
- **SWW-preheat** (LT-buffer → SWW) → een `warm`-flow `LTB → SWW`. Voorbeeld: `ltb_pre`. De SWW-node heet `SWW` (afgifte).
- **Afnemers** (appartementen met eigen kWh-meters, som via API) → kolom met `type: afnemer` + `afname`-flow van de afgifte ernaartoe. Het verschil afgifte − afname wordt automatisch een grijze verliesbaan (`showLoss`).

## Verliezen

Niet in de config. De pagina berekent per node met `showLoss: true` het verschil `Σin − Σuit` en tekent dat als grijze baan naar rechts. Geen aparte meter nodig.

## Groepen — Simplified-knop

De **Simplified**-knop bovenaan telt alle nodes met dezelfde `group`-tag op tot één balk en bundelt hun banen. Nodes zónder `group` blijven ongewijzigd. Je duidt groepen dus aan door eenzelfde tekst in `group` te zetten:

```json
{ "id": "GSHP1", "group": "GSHP" },
{ "id": "GSHP2", "group": "GSHP" }
```

→ in Simplified-modus één balk "GSHP". Idem voor meerdere CV-vertrekken (`group: "CV"`), ASHP's, enz. Standaard (knop uit) is de volledige versie zichtbaar.

## Schaling tussen vensters (kort)

Eén gedeelde schaal voor balken én banen, per view opnieuw berekend (`scale: auto`). Gevolgen:
- Een baan kan nooit groter zijn dan zijn balk (de balk ís de som van zijn banen).
- Groeit één baan, dan krimpen de andere relatief — vanzelf, ook voor onvoorspelbare kWh.
- Posities blijven stabiel omdat hoogte (data) en plaats (anker + packer) gescheiden zijn.

## Aanleveren — werkwijze

JSON is de uiteindelijke opslagvorm, maar niet de handigste om in te tikken. Gebruik het **Excel-invulblad** (`tools/sankey-invulblad.xlsx`) met tabbladen `Nodes`, `Flows`, `Meters`, `Valves` en zet het om met `tools/xlsx_to_config.py`. Posities fijnstemmen doe je nadien visueel in de bewerkersmodus.
