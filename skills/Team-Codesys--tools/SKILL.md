---
name: Team-Codesys--tools
description: 'Wegwijzer naar de lokale tools die CODESYS/Machine Expert-handwerk overnemen - declaraties uitlijnen, ongebruikte variabelen weghalen, stappen hernummeren, projecten repliceren, versies vergelijken, coredumps.'
when_to_use: 'Repetitief CODESYS-werk (opkuisen, hernummeren, kopiëren, vergelijken, GPL''s): kijk hier eerst. Ook bij exit 3 van lineoutvars/casesteps, ProjectReplicator-fouten, crash van ME-Project compare.'
---

# CODESYS-tools (Automotion) — welke bestaan er

Lokale hulpprogramma's die een specifiek stuk handwerk bij CODESYS/Machine Expert overnemen.
Werk verder altijd via de `mcp__CodesysServer__*`-tools ([[Team-Codesys--mcp]]); doe het werk
hieronder **niet met de hand** zolang er een tool voor bestaat.

- Paden naar `Tools/...` zijn **relatief** tegenover de `Tools/`-basismap. Waar die staat is
  machine-specifiek — zoek niet schijf-breed, haal het absolute basispad uit je eigen
  (persoonlijke/globale) config ([[Personal-Codesys--tools-locatie]]). Ontbreekt dat, vraag het
  aan de gebruiker en leg het daarna in je persoonlijke config vast.
- **lineoutvars / unusedvars / casesteps** zijn framework-dependent .NET 8-programma's (de
  **.NET 8 runtime** moet op de machine staan) die puur op **tekst** werken: code ophalen met
  `GetCode`, door de tool halen, terugschrijven met `WriteCode`/`ChangeCode`, dan `Compile`,
  en pas na bevestiging `SaveProject`.
- **Exit 3 = geweigerd** (lineoutvars, casesteps): het resultaat zou de betekenis van de code
  wijzigen — niet terugschrijven, en het melden. `unusedvars` kent geen exit 3.
- **Exit 1 is geen fout**: bij `unusedvars` = niets te verwijderen; bij lineoutvars/casesteps
  enkel met `--check` = er zou iets wijzigen. Exit 2 = verkeerde argumenten of I/O-fout.

## Wegwijzer

| Tool | Neemt over | Wanneer | Details |
|---|---|---|---|
| **line-out-variables** (`lineoutvars.exe`) | Declaraties van een POU/FB/functie/methode/GVL sorteren en uitlijnen volgens de conventie; instelbaar: commentaar boven of achter, lege regel tussen types. | Een VAR-blok staat rommelig, of vraag naar commentaarplaats/lege regels. | [references/line-out-variables.md](references/line-out-variables.md) |
| **remove-unused-variables** (`unusedvars.exe`) | Variabelen die een POU declareert maar nergens gebruikt uit de declaratie halen en als commentaar onderaan bewaren. Raakt nooit de interface (`VAR_INPUT`/`VAR_OUTPUT`/`VAR_IN_OUT`), globals of iets met een `{attribute}`. | Opkuisen na een refactor, "welke variabelen gebruikt deze POU niet meer?". | [references/remove-unused-variables.md](references/remove-unused-variables.md) |
| **case-stepnr-renumbering** (`casesteps.exe`) | De stapnummers van een `CASE`-toestandsmachine hernummeren naar een nieuw bereik, inclusief elke plek die ze vermeldt (labels, toewijzingen, vergelijkingen). | Stappen opschuiven, ruimte maken, bereik vrijmaken, in stappen van 10 zetten. | [references/case-stepnr-renumbering.md](references/case-stepnr-renumbering.md) |
| **ProjectReplicator** | Een volledig ME-project (code, visualisaties, libraries, hardware + I/O-mapping) van de ene draaiende MCP-instantie naar de andere kopiëren; bulkdata gaat machine-naar-machine, niet door de LLM. | Een project hergenereren, dupliceren, leegmaken en heropbouwen. Lees het blad **volledig** voor je iets wist. | [references/project-replicator.md](references/project-replicator.md) |
| **version-compare** (`me_compare.py`, `me_snapshot.py`, `me_report.py`, `me_gpl.py`) | Git-stijl change-report tussen twee versies van een `.library` of project (code, visu's, libraries, taken, devices/I/O), plus library parameters (GPL) lezen/vergelijken/zetten. Scripts in `scripts/version-compare/`. | Twee versies vergelijken, basis voor ReleaseNotes of review, GPL-waarden; ME's "Project compare" crasht met "Item has already been added". | [references/version-compare.md](references/version-compare.md), achtergrond in [references/version-compare-details.md](references/version-compare-details.md) |
| **CoreDump** (`cdmap-build.exe`, `cdump-read.exe`, `cdump-decode.exe`) | Een coredump van een draaiende PLC maken: uit de compile-file een adressenkaart (`.cdmap`), de dump van de PLC lezen, en die decoderen naar een map met `INDEX.md` die een LLM makkelijk leest. | De volledige toestand van alle variabelen op een moment vastleggen en offline analyseren. | `Tools/CoreDump/ReadMe.md` |

Nieuwe tool bijgemaakt? Zet hem in de tabel hierboven en geef hem een referentieblad
`references/<naam>.md` met het gebruik erin; de README bij de tool houdt de
implementatiedetails en het bouwen. Zie ook `Tools/ReadMe.md`.

---
*Versie 1.0.2 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
