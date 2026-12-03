---
name: pecker-meerlagig-stapelpatroon
description: Hoe meerdere lagen afleggen werkt in de Pecker-cyclus + de fix in ProductSettingsNaarCyclus (PAG101 Akzo)
metadata: 
  node_type: memory
  type: project
  originSessionId: 83b697c6-6340-4fbe-af06-6f744b7c9ac1
---

Meerlagig afleggen op de Pecker (Spider). Geverifieerd via runtime (juni 2026).

**Uitvoeringsmodel (BELANGRIJK):** de cyclus-engine voert per pallet **`AantalCyclusData[1]` slagen van patroonbeeld 1** uit. Meerdere lagen op één pallet = **N slagen in patroonbeeld 1**, elk met `CyclusData[i,1].LaagNr := i`. (NIET 1 patroonbeeld per laag — dat voert de engine niet uit; getest: `AantalCyclusData[1]=1` + laag 2 in patroonbeeld 2 → er werd maar 1 laag gelegd en de pallet resette na 6 stuks.)

**Telling per laag:** `stapelinfo.wMaxAantalProductenPerLaag[laag]` wordt door BerekenStapelinfo afgeleid uit **`cyclus.byDozenPerPatroon[laag]`** (runtime: exact gelijk). Dus `byDozenPerPatroon[1..lagen] := byTotaal` zetten (niet enkel `[1]`). `FB_DoosPos.Calc_LaagNrDoosNr`/`Calc_AantalInDoos` gebruiken `wMaxAantalProductenPerLaag[]` om door te schakelen naar de volgende laag.

**BELANGRIJK — welke afleg-functie draait (Pecker = DoosPositie!):** `FB_CalcCycle.Calculate` kiest o.b.v. `Positie[afleg].eType`: `PalletPositie`→`CalcAflegProductOpPalletPos` (heeft laag-Z), `ProductPositie`/`DoosPositie`→`CalcAflegProductOpProductPos`. Op de Pecker is `Positie[2]` (Doos_Positie) een **DoosPositie** (gezet door de positie-FB zelf, `FB_DoosPos` body, niet los instelbaar; `FB_PalletPos` zou PalletPositie zetten). Dus draait **`CalcAflegProductOpProductPos`** — die had origineel GEEN laag-term (Z = `coRef.Z − (rProduktHoogte+rOffsetHoogteProduct) − grijperhoogte + rHoogteGrijperOverProduct`, `wActieveDoosNr:=1` altijd) → elke laag op dezelfde Z (symptoom: laag 2 op 558 i.p.v. 416). `CalcAflegProductOpPalletPos` breekt hier sowieso af met `RETURN` want `pPalletPosSettings=0`. **Fix (juni 2026):** in `CalcAflegProductOpProductPos` `wActieveLaagNr:=Positie[in_wAflegNr].wLaagnr` zetten (na `wActieveDoosNr:=1`, met `IF bLaatsteProductGestapeld THEN wActieveLaagNr:=0`) en de Z-term vervangen door `−((rProduktHoogte+rOffsetHoogteProduct)*(wActieveLaagNr+1)) + (rHoogteProductenInElkaar*wActieveLaagNr)`. Bij laag 0 identiek aan origineel. NIET het positietype naar PalletPositie wijzigen.

**Afleghoogte per laag (pallet-variant):** komt NIET uit `DoosPosZ`/`Doos[].rAflegZ` (die zijn enkel voor tussenvellen). De robot-afleg-Z wordt in `FB_CalcCycle.CalcAflegProductOpPalletPos` berekend uit het laagnummer:
`coAfleg.Z := coRef.Z + iOffsetZ_Afleg − Pallet.lrHoogte − grijperhoogte + rHoogteGrijperOverProduct − (rProduktHoogte+rOffsetHoogteProduct)*(wActieveLaagNr+1) + rHoogteProductenInElkaar*wActieveLaagNr − rOffsetTssvel − rOffsetPallet`. Z-verschil per laag = `rProduktHoogte + rOffsetHoogteProduct − rHoogteProductenInElkaar`. `wActieveLaagNr` = `Positie[Doos].wLaagnr` (loopt op zodra de telling klopt). Z-as positief = naar beneden.

**De fix in `ProductSettingsNaarCyclus` (PAG101_ProduktSettings_Spider_XL_Akzo):** behoud de originele structuur (`AantalCyclusData[1]:=lagen`, één raster `Stapelpatroon[k,1]`, `CyclusData[i,1]` met `LaagNr:=i`, `byPatroonPerLaag[1..lagen]:=1`) en zet **`byDozenPerPatroon[1..lagen]:=byTotaal`** (dé fix voor de telling). Wis stale data: `byPatroonPerLaag`/`byDozenPerPatroon[lagen+1..MAX]:=0` en `AantalCyclusData[2..MAX]:=0`. `wIngesteldAantalLagen` gecapt 1..4.

**Activeren:** code downloaden, dan PAG101 verlaten zodat `ProductSettingsNaarCyclus` → `PRG_BerekenStapelinfo_Pecker` de cyclus + `Doos[]` herbouwen (anders blijft `stCyclus`/`Doos[]` retain/stale). Daarna evt. product opnieuw selecteren + opslaan in `.dat`.

**Reset-glitch tussen lagen (opgelost juni 2026):** symptoom = laag 2 wordt op dezelfde XY+hoogte als laag 1 gelegd. Oorzaak: `Positie[2].wAantalProductenOpPos` reset 0→6→0→6 (bereikt nooit 12), dus `wLaagnr` blijft heen-en-weer 0/1 → afleg-Z (uit `wActieveLaagNr`) blijft laag 0. Bron: in `Positie_2_Doos_Positie` staat `savedvars.stDoosInfo[DB2_10Pos].bAanwezig := fbAanvoerDozen.out_bDoosKlaarOmTeVullen` en `rTrig_ResetDoos(CLK:= ... OR bAanwezig=FALSE)` → `fbDoosPositie[1].Reset()`. `out_bDoosKlaarOmTeVullen` pulst nog steeds **1 scan laag** op elke laagovergang (ondanks de laag-inputs op FB_Aanvoer_Dozen), die puls wist de hele palletteller. FB_Aanvoer_Dozen-body is onleesbaar (GetCode faalt op FB), dus fix aan verbruikerskant: reset-trigger geguard met `AND (Positie[Doos].bVol OR Positie[Doos].bLaatsteProductGestapeld)` zodat een korte puls midden in een pallet niet meer reset; reset enkel nog bij volle/leeggedraaide pallet. NOG TE VERIFIËREN runtime: telling moet nu 0→6→12 lopen, en bij volle pallet (12) moet de doos-eject (out→FALSE, sustained) wél resetten voor de volgende pallet. `in_wMaxAantalLagen := fbHolder[1].stStapelInfo.wMaxAantalLagen` (=2, OK).

NB: op deze 2.1-build werkt `ChangeCode` nu wél voor ACTIONS (in tegenspraak met [[codesys-mcp-edit-tools]]) — gericht patchen lukte.

Actieve data: `PROJ_Pecker.fbHolder[1].stCyclus`/`.stStapelInfo`/`.stProduktData`. Globale `Positie[2]` = Doos_Positie (telling/laag runtime). Afleg-Z: `FB_CalcCycle;Dozen;CalcAflegProductOpPalletPos` (term `-(rProduktHoogte+rOffsetHoogteProduct)*(wActieveLaagNr+1)+rHoogteProductenInElkaar*wActieveLaagNr`). Referentie cyclus-opbouw: `FB_Holder.Commands.MaakNieuwPatroon`. Zie [[pecker-patroondata-buffers]], [[pecker-noodstop-vacuum-trajectorybits]].
