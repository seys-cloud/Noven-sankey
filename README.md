# Noven – Energie-Sankey

Webpagina die per project de energiestromen (HVAC + elektriciteit) van de Noven-installaties als Sankey-diagram toont. Config-gedreven, gehost via GitHub Pages, data later uit DataMiner via Supabase.

## Structuur

| Pad | Inhoud |
|---|---|
| `index.html` | De Sankey-app (homepage). Werkt standalone; data komt nu uit ingebouwde demo-waarden. |
| `flowcharts.html` | De vorige flowchart-site (bewaard). |
| `config/plein-publiek.json` | Voorbeeldconfig (bron van waarheid voor één project). |
| `docs/sankey-config-schema.md` | Volledige beschrijving van het config-formaat. |
| `tools/sankey-invulblad.xlsx` | Invulblad om een projectconfig op te stellen. |
| `tools/xlsx_to_config.py` | Zet het invulblad om naar config.json. |

## Hosting (GitHub Pages)

Repo `seys-cloud/Noven-flowcharts`, branch `main`. Pages serveert `index.html` op de project-URL. De vorige flowcharts blijven bereikbaar via `/flowcharts.html`.

## Status

Research/preview. De getoonde waarden zijn fictieve demo-data tot de DataMiner-koppeling en de Supabase-laag (database, dagelijkse opslag om middernacht, auth) er zijn. De bewerkingsmodus is voorlopig zichtbaar op basis van een eenvoudige rol-vlag (`currentUser`) tot Supabase Auth gekoppeld is.

## Nieuw project toevoegen

1. Vul `tools/sankey-invulblad.xlsx` in (tabbladen Nodes / Flows / Meters / Valves).
2. `python tools/xlsx_to_config.py invulblad.xlsx <project-id> "<Naam>"` → config.json.
3. Config in de app/Supabase laden. Posities visueel fijnstemmen via de bewerkingsmodus.
