---
name: fb-aanvoer-dozen-2-band-klep
description: FB_Aanvoer_Dozen_2 (transportband + klep i.p.v. dozenvormer + spreider) in Pecker_ME21_21
metadata: 
  node_type: memory
  type: project
  originSessionId: 2241ebf6-2d0d-4b17-846d-a3724c93d0b3
---

Versie 2 van de dozen-aanvoermodule in Pecker_ME21_21 (poort 52301), aangemaakt 2026-07-10.

**Concept:** i.p.v. dozenvormer + pneumatische kleppenspreider werkt `FB_Aanvoer_Dozen_2` met een **transportband** (starten/stoppen, `out_Q_Transportband`) en een **klep** (`out_Q_KlepTegenhouden`: TRUE=doos tegenhouden op vulpositie, FALSE=weg zodat volle doos passeert). Doospresence via `in_I_DoosAanwezig` (fotocel). Stappen: 0 rust → 10/15 band aan tot doos tegen klep → 20/30 vullen tot `in_bVullenKlaar` (of laag>=maxlagen) → 600/610/615 klep weg + band → volle doos af → 620 klep terug tegen → nieuwe doos. Zachte stop stap 60, error 900/999. Manueel: `in_bManBandVooruit` (jog, stap 500), `in_bMaakNieuweDoos`, `in_bDoosManueelAfvoeren`.

**Ontwerpkeuze (belangrijk):** nieuwe FB behoudt de VOLLEDIGE oude interface van [[pecker-me22-aanvoer-herbouw]]'s FB_Aanvoer_Dozen (alle legacy in/outputs, zelfde namen) zodat alle externe lezers + onleesbare visualisaties blijven compileren. Legacy `out_bSpreiderBoven`/`out_bSpreiderOnder` worden constant TRUE gehouden → spider-interlocks (Cyclus wisselpositie, StartenEnStoppen vrijgave) blijven vrij zonder edits daar.

**Wijzigingen aangebracht:**
- Nieuw: DUT `ST_Settings_AanvoerDozen_2` (tMaxTijdDoosAanvoeren/Afvoeren, tNalooptijdBand), FB `FB_Aanvoer_Dozen_2` — beide in map `...Standaard Pecker;FB`.
- `Global_Variables_Pecker`: `fbAanvoerDozen` omgetypt naar `FB_Aanvoer_Dozen_2`; global `stSettings_AanvoerDozen_2` toegevoegd (oude blijven).
- `IO_variables_Standaard_Pecker`: `I_DoosAanwezig %MX5.3`, `Q_Transportband %MX9.1`, `Q_KlepDoosTegenhouden %MX9.2`.
- Call-site `PROJ_Pecker;11_Afvoer;Aanvoer_Dozen`: herbedraad (settings→_2, in_I_DoosAanwezig, nieuwe outputs). Legacy dozenvormer/spreider-outputs blijven meegeschreven (blijven FALSE).
- `StartenEnStoppen_Spider_1`: dozenvormer-blokkeer (in_I_DozenVormer_*) vervangen door blokkeer op `fbAanvoerDozen.out_bErrorActief` (anders blokkeert spider-start altijd want die inputs zijn nu FALSE).
- `PRG_Simulation`: sim voor I_DoosAanwezig (tDoosAanvoeren 2s).

Oude `FB_Aanvoer_Dozen` POU + `ST_Settings_AanvoerDozen` DUT blijven onaangeroerd in het project. Schone compile + opgeslagen.
