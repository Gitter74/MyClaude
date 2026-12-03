---
name: pecker-patroondata-buffers
description: "Actieve patroon/product-data zit in fbHolder[1].stCyclus/.stProduktData/.stStapelInfo, NIET in fbDoosPositie (dode locals); PAG101 quit bewaart enkel als Pallet.lrBreedte>0"
metadata: 
  node_type: memory
  type: project
  originSessionId: d124b827-ab16-4edd-bfcc-68ba6b6d3465
---

In Pecker_ME22_11 zitten de **actieve** patroon-/productbuffers in **`fbHolder[1]`**: `stCyclus` (ST_Cyclus), `stProduktData` (ST_Settings_Product — diameter `rProduktBreedte[1]` én doosmaten `rDoosBreedte/Diepte/Hoogte`), `stStapelInfo` (ST_StapelInfo). Gevuld door de `fbPatroonHandler`-queue bij laden (`PRG_LoadSaveCyclus`→stCyclus uit .dat, `PRG_LoadSave_SettingsProduct`→stProduktData uit .prd, `PRG_BerekenStapelinfo_Pecker`→stStapelInfo).

`FB_DoosPos` doet `Positie[Doos_Positie].PatroonInfo := in_itfHolder.stHolderInfo` (pointers naar de holder-buffers). **Let op:** `fbDoosPositie[1].Cyclus/.Produktdata/.Stapelinfo` zijn dode/ongebruikte locals (altijd 0) — NIET live uitlezen om de actieve data te checken; lees `fbHolder[1].st*` of `Positie[..].PatroonInfo.p*^`.

**Bewaren bij verlaten PAG101_..._Akzo (quit-tak):** roept `ProductSettingsNaarCyclus()` en schrijft dan `.dat`+`.prd` rechtstreeks weg (SysFile23), maar enkel binnen guard `IF sNaam_Cyclus<>'' AND pCyclus^.lrProduktBreedte[1]>0 AND pCyclus^.Pallet.lrBreedte>0`. Is de **doosbreedte 0** (`rDoosBreedte=0` → `Pallet.lrBreedte=0`), dan wordt stil niets bewaard. Diameter = `rProduktBreedte[1]`. Files in `usr/Patronen/<naam>.dat`+`.prd`. Zie [[codesys-mcp-edit-tools]] (ReadVariables kan geen multidim-index).
