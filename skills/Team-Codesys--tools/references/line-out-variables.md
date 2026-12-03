# line-out-variables — declaraties sorteren en uitlijnen

Sorteert en lijnt de **declaraties** (het `Variables`-gedeelte) van een POU,
functieblok, functie, methode, property-accessor of GVL uit. Raakt de
implementatiecode nooit aan.

> Het pad hieronder is **relatief** tegenover de `Tools/`-basismap. Waar die map op
> jouw machine staat, is machine-specifiek — zoek er niet schijf-breed naar, maar haal
> het absolute basispad uit je eigen (persoonlijke/globale) config. Ontbreekt dat, vraag
> het dan aan de gebruiker en leg het daarna in je persoonlijke config vast.

## Wanneer

Zodra een variabelenblok rommelig staat: ongesorteerd, niet uitgelijnd op de `:`,
of met inconsistente inspringing. Laat de tool het doen — de conventie zit erin
gebakken en de tool weigert elke wijziging die de declaraties inhoudelijk zou
veranderen.

## Aanroepen

De tool is een **standalone console-programma** (`Tools/line-out-variables/lineoutvars.exe`);
hij is niet in de MCP-server geïntegreerd en werkt puur op tekst. Twee manieren:

1. **Via de LLM (jij), op het open project** — de gewone werkwijze:
   - `mcp__CodesysServer__GetCode` met `onlyVariables: true` → het `Variables`-blok.
   - Geef die tekst aan `lineoutvars.exe`.
   - Schrijf het resultaat terug met `mcp__CodesysServer__WriteCode`
     (of `ChangeCode`), dan `Compile`, en pas na bevestiging `SaveProject`.

   ```
   type vars.txt | lineoutvars                 # stdin -> stdout
   lineoutvars --in vars.txt --out vars.txt    # in place (ook naar stdout)
   lineoutvars --text "VAR ... END_VAR"
   ```
   Opties: `--no-sort` (enkel uitlijnen, volgorde ongemoeid), `--no-reorder`
   (blokvolgorde ongemoeid), `--check` (schrijft niets, exit 1 als er iets zou
   wijzigen), `--comments above|trailing` en `--blank-between-types` (zie
   *Instellingen*), `--config <bestand>` / `--no-config`, `--version`.

2. **Als knop in Machine Expert** — het Script Command uit
   `Tools/line-out-variables/ME script/` sorteert het **open venster** in één klik,
   met automatische backup. Dat is voor interactief gebruik door de mens, los van
   de LLM; het roept diezelfde `lineoutvars.exe` aan met dezelfde instellingen.

## Instellingen (`lineoutvars.json`)

De tool leest zijn instellingen uit `lineoutvars.json` — eerst in de huidige map,
anders naast `lineoutvars.exe`. Staat er nergens één, dan maakt hij er zelf één aan
naast de exe, met alle sleutels en hun uitleg erin, en meldt dat op stderr. Dat is
normaal gedrag bij een eerste run, geen fout — stdout blijft zuiver het resultaat.
De commandolijn wint van het bestand. De sleutels die de layout zichtbaar veranderen:

| Sleutel | Resultaat |
|---|---|
| `sortVariables: true` (standaard) | Variabelen binnen een blok worden gesorteerd: eerst de eenvoudige types, dan op type en naam. |
| `sortVariables: false` | Niets wordt herschikt — de tool **lijnt enkel uit**. Voor declaraties waarvan de volgorde iets betekent (hardwarevolgorde, telegram, groepering per machinedeel). Staat los van `reorderBlocks`, dat hele blokken verplaatst. |
| `commentPlacement: "above"` (standaard) | Elk commentaar blijft staan waar het staat; een `///`-doc bóven een variabele blijft erboven. |
| `commentPlacement: "trailing"` | Die `///`-docs verhuizen naar áchter de variabele als `//`-commentaar, uitgelijnd in één kolom over alle blokken. |
| `blankLineBetweenTypes: true` | Lege regel tussen twee variabelen van een verschillend type, in de blokken die gesorteerd worden. Doet niets wanneer `sortVariables` uit staat. |

`{attribute ...}`-pragma's blijven altijd boven de variabele, en commentaar bij een
declaratie die over meerdere regels loopt verhuist niet. **Wijzig die instellingen niet
op eigen houtje** — het is een teamkeuze; volg wat er in `lineoutvars.json` staat, of
gebruik eenmalig `--comments trailing` / `--blank-between-types` als de gebruiker daar
expliciet om vraagt.

Versie van de tool: `lineoutvars --version`; wijzigingen per versie staan in
`Tools/line-out-variables/RELEASE-NOTES.md`.

## Exit codes (route 1)

| Code | Betekenis |
|---|---|
| 0 | Gesorteerd (met `--check`: al correct). |
| 1 | Alleen `--check`: zou wijzigen. |
| 2 | Verkeerde argumenten of een I/O-fout. |
| 3 | **Geweigerd**: het resultaat zou niet dezelfde variabelen declareren — niet terugschrijven. |

Exit 3 is de zelfbescherming van de tool (zie hieronder), geen bug. Het resultaat
op stdout is direct bruikbaar: schrijf het ongewijzigd terug met `WriteCode`.

## Wat de tool bewust NIET doet — en waarom dat correct is

- **`VAR_INPUT` / `VAR_IN_OUT` / `VAR_OUTPUT` niet sorteren.** Hun volgorde is de
  signatuur van het blok.
- **Blokken niet samenvoegen.** Variabelen blijven in hun eigen blok, ook bij
  meerdere blokken van hetzelfde type.
- **Blokken niet onveilig herordenen.** De spec-volgorde (`VAR CONSTANT`, `VAR_INPUT`,
  `VAR_IN_OUT`, `VAR_OUTPUT`, `VAR_STAT`, `VAR_INST`, `VAR`) wordt toegepast, behálve wanneer een
  `VAR_IN_OUT` vóór een `VAR_INPUT` staat: die wisselen zou positionele
  parameterbinding bij bestaande aanroepers breken. Dat meldt de tool
  (`ReorderSkippedReason`). `VAR_OUTPUT` mag wél verhuizen (outputs binden op naam).
- **Nooit de declaraties inhoudelijk wijzigen.** Vóór elke write vergelijkt de tool
  een volgorde-onafhankelijke vingerafdruk (`GetDeclarationSignature`) vóór en na;
  bij verschil wordt het blok overgeslagen. Zie je `skipped` met dat als reden,
  dan is dat de tool die zichzelf tegenhoudt — geen bug.

## Bekende beperking

Property-accessors (`Get`/`Set`) in een map ónder de POU kunnen door de MCP-
scripting-API (`WriteCode`) niet geschreven worden. Sorteren via de exe lukt wel,
maar het terugschrijven faalt voor die accessors — behandel ze desnoods los.

## De conventie die de tool afdwingt (ter referentie)

- Groepsvolgorde: `VAR CONSTANT`, `VAR_INPUT`, `VAR_IN_OUT`, `VAR_OUTPUT`, `VAR_STAT`, `VAR_INST`, `VAR`.
- 4 spaties inspringing per variabele; de `:` uitgelijnd over álle blokken op
  dezelfde kolom; één lege regel tussen een `END_VAR` en het volgende `VAR_...`.
- Sorteren (enkel buiten `VAR_INPUT`/`VAR_IN_OUT`/`VAR_OUTPUT`): eerst
  eenvoudige types (BOOL, INT, …) vóór complexe (structs, enums, …), daarna op type.
  Met `sortVariables: false` wordt er niet gesorteerd en enkel uitgelijnd.
- Commentaar hoort bij de juiste variabele: een `///`-regel erbóven hoort bij de
  variabele eronder; commentaar op dezelfde regel of eronder (meerregelig) blijft
  bij die variabele. Of dat commentaar bóven of áchter de variabele terechtkomt,
  bepaalt `commentPlacement` in `lineoutvars.json` (zie hierboven).

Volledige spec: `Tools/line-out-variables/Code/line-out-variables.md`.
Implementatiedetails: `Tools/line-out-variables/Code/README.md`.
Overzicht van alle tools: [[Team-Codesys--tools]].
