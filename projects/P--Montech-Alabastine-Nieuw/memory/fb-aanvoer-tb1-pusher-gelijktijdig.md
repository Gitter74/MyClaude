---
name: fb-aanvoer-tb1-pusher-gelijktijdig
description: FB_Aanvoer_TB1 (Pecker) - afduwer-cyclus en takt-cyclus lopen gelijktijdig; sleutelmechanisme iEersteDoos/rCheckLengteBaan en de 3 fixes
metadata: 
  node_type: memory
  type: project
  originSessionId: 74762fa0-7682-4bdf-9c16-bfa6b04b4ab9
---

In `FB_Aanvoer_TB1` (instance `Global_Variables_Pecker.fbAanvoerAB2`, project Pecker_ME21_20) lopen de **afduwer-cyclus** (`Cyclus_Afduwer`, `uiStepNr_afduwer`) en de **takt/aanvoer-cyclus** (hoofd-CASE `uiStepNr`) gelijktijdig. Pusher-stap heet `uiStepNr_afduwer` (gebruiker noemt dit soms "uiStepNr_Pusher").

**Sleutelmechanisme** (bovenaan de FB, "Calc eerste doos"):
- `iEersteDoos` = index van de voorste doos waartegen de takt-cyclus alle posities meet. = `in_uiAantalPerGroep+1` (volgende groep) zolang de huidige groep afgeduwd wordt (`uiStepNr_afduwer>0 AND xPusherStarted`), anders `1`.
- `rLengteBaan` = L (= `in_rAfstandMiddenAfduwer`, eindpositie aan de afduwer). `rCheckLengteBaan` = L, maar **L-450** wanneer `uiStepNr_afduwer>0 AND xPusherStarted` (volgende groep mag tijdens het pushen tot L-450 takten).
- Takt-gate stap 15: `IF (uiStepNr_afduwer=0) OR (xPusherStarted)` — terwijl pusher uit is maar nog niet "started" mag NIET getakt worden.

**Drie fixes (juni 2026):**
1. `iEersteDoos:=1` ontbrak in de ELSE-tak (pusher idle) → `arDozen[0]` bounds-fout bij opstart + verkeerde doos-referentie na elke afduwbeurt. Toegevoegd.
2. **Dubbele afduwslag**: stap 25 (groep compleet → "geen plaats meer" → stap 30 → 40) had als enige weg naar de push-trigger geen `uiStepNr_afduwer=0`-guard. Daardoor werd de volgende groep op L-450 geparkeerd en een push gequeued die losbarstte zodra de pusher terug in was (boxes 450mm te kort). Conditie aangevuld met `(uiStepNr_afduwer=0) AND ...`. Stap 40 is de ENIGE plek die de pusher start (`IF uiStepNr_afduwer=0 THEN uiStepNr_afduwer:=10`); alle wegen ernaartoe moeten `uiStepNr_afduwer=0` als guard hebben.
3. **Harde L-450 begrenzing**: de basis-D-takt in stap 20 was niet hard begrensd. Toegevoegd: als `(uiStepNr_afduwer>0) AND (xPusherStarted) AND ((arDozen[uiAantalDozen]+rTakt-arDozen[iEersteDoos])>rCheckLengteBaan)` → naar nieuwe **wacht-stap 22** i.p.v. (gedeeltelijk) takten. Stap 22 houdt klep dicht en hervat (`uiStepNr:=20`) zodra `uiStepNr_afduwer=0 OR xPusherStarted=FALSE`. Voorste-doos-na-takt = `arDozen[uiAantalDozen]+rTakt-arDozen[iEersteDoos]`. (Gap-takt en stap 28 waren al begrensd op rCheckLengteBaan.)

4. **Bewaking doos op verboden moment**: input `in_bBewaakDoosVerbodenMoment: BOOL` is de **aan/uit-optie** (niet de detectie!). Detectie = **opgaande flank op de doossensor** `in_I_DoosSensor` (geheugen `xDoosSensorOud`). Vlak na het "Onmiddellijk stoppen"-blok (vóór de WHILE/CASE): `IF (in_bBewaakDoosVerbodenMoment) AND (uiStepNr>0) AND (uiStepNr<900) AND (in_I_DoosSensor AND NOT xDoosSensorOud) AND (in_pstAxe^.stStat.bMoving OR (uiStepNr=22)) THEN out_sErrorTxt + uiStepNr:=900; END_IF` gevolgd door `xDoosSensorOud:=in_I_DoosSensor;`. "Band beweegt" = `in_pstAxe^.stStat.bMoving` (veld in ST_Stat_AxeMontech). (Iteratie-historie: eerst flank op in_bBewaakDoosVerbodenMoment → die bleef continu hoog → daarna niveau → uiteindelijk: optie-flag + flank op de doossensor. Optie-flag heette eerst `in_I_ProductVoorSensor`, hernoemd naar `in_bBewaakDoosVerbodenMoment`.)

Zie ook [[codesys-mcp-edit-tools]] (GetCode/RunScript-output kapot op deze 2.1-build; lezen/schrijven via RunScript→bestand→Read).
