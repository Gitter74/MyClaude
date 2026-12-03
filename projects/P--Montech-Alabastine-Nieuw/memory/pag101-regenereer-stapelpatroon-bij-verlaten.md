---
name: pag101-regenereer-stapelpatroon-bij-verlaten
description: PAG101 (optie B, settings=baas) bouwt bij VERLATEN de cyclus uit de settings en schrijft .dat+.prd RECHTSTREEKS via SysFile (NIET via fbPatroonHandler.Save, die herlaadt)
metadata: 
  node_type: memory
  type: project
  originSessionId: 84d79914-98ee-4489-a6c6-f8a39b6aec4d
---

Bij het VERLATEN van PAG101 (Productsettings) wordt het stapelpatroon automatisch
herberekend o.b.v. de ingestelde productsettings.

Geïmplementeerd in `PAG101_ProduktSettings_Spider_XL_Akzo` (= de pagina die in het
Pecker-project effectief als PAG101 draait, aangeroepen vanuit
`PRG_Display_Pecker_XL.Paginas`), in de bestaande `wPageAction = 3`-tak
("ACTIONS ON QUITING A PAGE", getriggerd door `Trig_QuitingPage` f_trig),
vlak vóór de bestaande `fbPatroonHandler.Save(...)`.

**Why:** de operator past op TAB1 de product-/doosmaten en `iAantalPerGroep` aan. Die
gingen enkel naar `pProduktData^`, niet naar de **cyclus** (`stCyclus` = de eigenlijke
stapelpatroon-structuur met `Stapelpatroon[]` + `CyclusData` opname/afleg). Daardoor
kwamen de maten niet in het patroon én leken ze "niet bewaard" (cyclus .dat hield oude
maten). Gewenst: maten direct in de cyclus + opname/afleg automatisch berekend (GEEN
herschaling).

**How to apply:** in de `wPageAction = 3`-tak (vóór `fbPatroonHandler.Save`) wordt de
cyclus `in_stInfo.pCyclus^` **gericht bijgewerkt** uit `in_stInfo.pProduktData^`
(geen sysmemset/wipe): `lrProduktBreedte/Diepte/Hoogte[1]`, `Pallet.lrBreedte/Diepte/Hoogte`,
`iMaxAantalLagen:=1`, `byPatroonPerLaag[1]:=1`, `byDozenPerPatroon[1]:=N`,
`Stapelpatroon[i,1].X/Y` (rij gecentreerd in doos), `CyclusData[1,1]` opname/afleg-coords
+ config `SHL(1,N)-1`. Daarna `PRG_BerekenStapelinfo_Spider(...)`. Hulpvariabelen in de
pagina: `byAantal_Patroon`/`rTotaleBreedte_Patroon`/`lrStartX_Patroon`/`dwConfig_Patroon`.
Edit gedaan met WriteCode (volledig Code-blok). Grijper/richting/producttype blijven
behouden → BerekenStapelinfo faalt niet → stapelinfo wordt niet gewist.

BELANGRIJK — de **doosmaat = de palletmaat**: TAB1 bewerkt `pStapelInfo^.Pallet.lrBreedte/
lrDiepte/lrHoogte` (NIET `pProduktData^.rDoosBreedte`, die blijft 0). De quit-opbouw leest de
doosmaten dus uit `in_stInfo.pStapelInfo^.Pallet.lr*` (LREAL → `LREAL_TO_REAL` voor de REAL-rekenkundige
delen) en schrijft ze in `pCyclus^.Pallet.lr*`. Productmaten komen wél uit `pProduktData^.rProdukt*[1]`.
Eerder fout: doos uit `pProduktData^.rDoos*` gelezen → guard `rDoos>0` faalde → cyclus bleef leeg →
`rOriginele=0` → melding "breedte groter dan originele". (Live geverifieerd met ReadVariables:
`stStapelInfo.Pallet`=300/200/100, `produktData.rDoosBreedte`=0, `cyclus`=0, `bStapelinfoIngevuld`=FALSE.)

In de IN-PAGE-tak (`wPageAction = 2`, na de `itfHolder=0`-check) worden ook de
`pStapelInfo^.rOriginele Breedte/Diepte/Hoogte[1..2]` gelijkgezet aan
`pProduktData^.rProdukt*[1..2]`. Anders geeft `PRG_Check_ProductSettings.Check_rProduktBreedte1`
de melding *"productbreedte kan niet groter zijn dan de productbreedte in het stapelpatroon"*:
`rOriginele*` is de ontwerpmaat uit de .dat (FB_PatroonHandler zet ze bij laden =
`pCyclus^.lrProdukt*`), en "vergroten mag niet". Omdat het patroon hier net uit de settings
gebouwd wordt, moet de originele = de ingestelde maat (constraint effectief uit).

FINALE AANPAK (quit-only): gewenste flow van de gebruiker = product kiezen → `.dat`+`.prd` laden
en TONEN (niet aanraken) → params bewerkbaar → bij VERLATEN de gewijzigde params overnemen in het
stapelpatroon → beide bestanden opslaan. De opbouw zit in een **actie `ProductSettingsNaarCyclus`**
(bouwt cyclus uit params + roept `PRG_BerekenStapelinfo_Spider`), en die wordt ENKEL aangeroepen in
de verlaten-tak (`wPageAction=3`) vlak vóór `fbPatroonHandler.Save` (slaat `.dat`+`.prd` op).
In de in-page-tak (`wPageAction=2`) wordt NIET meer in cyclus/stapelinfo geschreven (geen `rOriginele`-
hack, geen continue rebuild) — anders werd het zojuist geladen product overschreven/leeggemaakt.
`ProductSettingsNaarCyclus` neemt ook grijpernr (→ `cyclus.GrijperNr`, vóór Bereken) en doos-hoogte
(→ na Bereken `stapelinfo.Pallet.lrHoogte := cyclus.Pallet.lrHoogte`) over.

EERDER GEPROBEERD & VERWORPEN: continue rebuild in-page (elke cyclus) — maakte bij het laden van een
ander product alles leeg, want het overschreef het net geladen `.dat`-patroon. Daarom quit-only.

CRUCIAAL INZICHT over `fbPatroonHandler.Save`: die **herlaadt eerst het bestaande `.dat`** (queue stap 111:
`IF FileExist THEN PRG_LoadSaveCyclus laden`), DAN controleert stap 150 `produktData.rProduktBreedte[1] >
cyclus.lrProduktBreedte[1]` (toont MsgBox, na ~1s timeout → fout "max tijd laden patroon (step 150)" →
queue vast op 999), en PAS dan (stap 200-220) bewaren + `BerekenStapelinfo`. Het framework behandelt het
`.dat`-patroon dus als BAAS: de Save gooit een vooraf opgebouwde cyclus weg door te herladen, en de `.prd`
mag enkel VERKLEINEN binnen het patroon. Daarom werkt "cyclus opbouwen vóór Save" niet.

OPTIE B (settings=baas, gekozen door gebruiker): in de verlaten-tak wordt na `ProductSettingsNaarCyclus()`
het patroon **RECHTSTREEKS naar bestand geschreven** met `SysFile23.SysFileOpen('w')/SysFileWrite(ptr,
SIZEOF(struct))/SysFileClose` (raw struct dump, net als FB_PatroonHandler.New): cyclus -> `.dat`,
produktData -> `.prd`. GEEN `fbPatroonHandler.Save` meer (die herlaadt). Pad =
`concat3(sDirectory_*, sNaam_*, sExtensie_*)` uit `in_stInfo`. Enkel schrijven als cyclus geldig
(`lrProduktBreedte[1]>0 AND Pallet.lrBreedte>0`), anders zou je het `.dat` opnieuw corrupt maken.
Hulpvariabelen: `dwFileHandle`/`bOkSchrijfCyclus`/`bOkSchrijfProduktdata`/`sFilePad_Cyclus`/`sFilePad_Produktdata`.
NB: inline gezet (niet als aparte actie) omdat een NIEUW object aanmaken niet kan terwijl de PLC online is
("affects a device you are currently logged into"); bestaande code wijzigen (WriteCode/ChangeCode) kan wél.

QUEUE-DEBLOKKEREN bij vastloop (stap 999): `PatroonActies[1..50].AcknowledgeFailed:=TRUE` +
`stStapelInfo.bLadenPatroonBezig:=FALSE` via WriteVariables. Corrupt `usr/Patronen/test.dat` (lege cyclus
uit eerdere experimenten) blijft de oorzaak van die vastlopers → moet via de patroonlijst verwijderd of
met geldige doos/breedte op PAG101 herschreven worden (optie B doet dat nu).

QUEUE-JAM die we tegenkwamen: de SAVE-queue van `FB_PatroonHandler` (`PatroonActies[1..50]`) liep
vast op stap 999 omdat stap 150 de fout *"ingestelde breedte > breedte patroon"* gaf
(`produktData.rProduktBreedte[1] > cyclus.lrProduktBreedte[1]`, toen cyclus nog 0 was uit een corrupt
`usr/Patronen/test.dat`). Stap 999 blijft hangen tot `PatroonActies[idx].AcknowledgeFailed:=TRUE`
(of `out_sErrorTxt=''`). Elke pagina-verlating queut een nieuwe (falende) save → queue vol → geen
stapelinfo → "Selecteer eerst een product". Recovery: via WriteVariables alle
`PatroonActies[1..50].AcknowledgeFailed:=TRUE` + `stStapelInfo.bLadenPatroonBezig:=FALSE`. De SAVE-flow
zelf: stap 150 (maatcontrole) → 200/205/210 (schrijf .dat/.prd) → 220 (BerekenStapelinfo, zet
`bStapelinfoIngevuld`). SAVE herlaadt de cyclus NIET; een `cyclus=0` komt van een LOAD-actie.

LET OP:
- NIET `fbHolder[1].MaakNieuwPatroon(...)` gebruiken: die doet `sysmemset(stCyclus)` →
  grijper/richting weg → `PRG_BerekenStapelinfo_Spider` faalt en doet `sysmemset(stapelinfo)`
  (zie de ELSE-tak in die PRG) → TAB1-velden die uit `pStapelInfo^` lezen tonen 0. Daarom
  de gerichte bijwerking zonder wipe.
- Forceert wel 1 laag (`iMaxAantalLagen:=1`, `wIngesteldAantalLagen:=1`); enkel voor
  1-laags rij-patroon (door gebruiker bevestigd). Meerdere lagen vergt uitbreiding.
- Eerder een tussenstap met `_Pecker`-kern geprobeerd: brak starten met
  *"Selecteer eerst een product"* (Pecker-kern leest `SlagInfo[]`/`wAantalSlagenPerDoos`,
  niet ingevuld op de Akzo-pagina → lege StapelInfo → `Cycle[1,1,2].bMogelijk=FALSE` in
  `StartenEnStoppen_Spider_1`). Producten op deze machine zijn Spider-representatie.
- `fbHolder` is globaal (`04_Spider;Spider_Variables`, `ARRAY[1..AANTAL_PRODUCTHOLDERS]`);
  deze Akzo-pagina hoort bij holder 1. `in_stInfo` wordt gezet in
  `PAG100_Operating_Pecker_XL;ShowHolder` (`:= in_itfHolder.stHolderInfo`).
- WriteCode i.p.v. ChangeCode gebruikt voor multi-line edits: ChangeCode matcht `\n`
  niet tegen de opgeslagen `\r\n`, dus multi-line oldStrings falen.

UPDATE 2026-06-17 (project `Pecker_ME22_11`): de gebruiker heeft de `PRG_BerekenStapelinfo_Spider(...)`-aanroep
in `ProductSettingsNaarCyclus` **uitgecommentarieerd** en vult de cyclus/stapelinfo zelf in. De actie zet nu
op het einde zelf `pStapelInfo^.bStapelinfoIngevuld := TRUE` en `pProduktData^.bDataOvergenomen := TRUE`
(de twee vlaggen die `Cycle[1,1,2].bMogelijk` blokkeerden). **Valkuil die we vonden:** zonder
BerekenStapelinfo wordt de **grijper-pointer `pStapelInfo^.pGrijper` nooit gekoppeld** → ongeldige pointer
→ `pGrijper^.sGrijpernaam` leest rommel/leeg → check `Check_wGrijperNr` (PRG_Check_ProductSettings_Pecker)
zet *"grijpergegevens grijper 1 niet ingevuld"* → `Positie[2].bAflegBerekenenOK=FALSE` → opnieuw "Selecteer
eerst een product". Grijper 1 zélf was wél geconfigureerd (`stSettings_Manipulatoren.stSettings_Grijper[1].sGrijpernaam='Grijper1'`),
alleen de pointer ontbrak; `produktData.wGrijperNr` stond bovendien op 0 terwijl `stapelinfo.wGrijperNr=1`.
**Fix toegevoegd in het grijper-blok van `ProductSettingsNaarCyclus`** (gecompileerd+opgeslagen): IF-conditie
uitgebreid met `AND (wGrijperNr<=AANTAL_GRIJPERS)`, en binnenin
`pStapelInfo^.pGrijper := ADR(stSettings_Manipulatoren.stSettings_Grijper[wGrijperNr])` +
`pProduktData^.wGrijperNr := pStapelInfo^.wGrijperNr`. Werkt enkel als `stapelinfo.wGrijperNr>0` (bij een
gloednieuw product kan die 0 zijn → dan nog geen grijper gekoppeld; evt. default op 1 nodig).

VERVOLG (zelfde manuele-invul-lek): wachtpositie te diep → oorzaak `pStapelInfo^.Doos[1].rProduktHoogte=0`
(produktdata/cyclus hadden wél 100). De opname/wachtpositie-Z = `coRef.Z − (Doos[wActieveDoosNr].rProduktHoogte+offset)
− grijperhoogte (+ rHoogteGrijperOverProduct) − rWachtAfstandOpname` (in `FB_CalcCycle;Dozen;CalcOpnameProductOpProductPos`);
bij producthoogte 0 zakt hij ~producthoogte te diep. Normaal zet `…_Spider;Invullen` `Doos[].rProduktHoogte := produktdata.rProduktHoogte[byProduktTypeNr]`.
**Fix in ProductSettingsNaarCyclus** (gecompileerd+opgeslagen): `FOR i:=1 TO BYTE_TO_INT(byAantal_Patroon) DO Doos[i].rProduktHoogte := produktData.rProduktHoogte[1]; END_FOR`
(alle dozen in het patroon, want de opname doorloopt `Doos[wActieveDoosNr]`), én de slotregel `Pallet.lrHoogte := 0`
gewijzigd naar `:= pCyclus^.Pallet.lrHoogte` (doos-hoogte niet meer wegnullen).
ALGEMEEN PATROON: door BerekenStapelinfo niet te draaien blijven ALLE per-doos stapelinfo-velden 0/leeg
(`pGrijper`, `rProduktHoogte`, en wrs. nog `rProduktBreedte/Diepte`, `dwOpname/AflegConfig`, `rOpnameX/rAflegX`,
`wAantalProductenPerPallet`); elk symptoom is meestal weer zo'n niet-gevuld veld. Robuuste oplossing = toch
BerekenStapelinfo (laten) draaien i.p.v. veld-per-veld pleisteren.

NB: ChangeCode op een POU met actions is ambigu; target het programmablok met
`absolute=true` + volledig pad. Multi-line oldStrings falen op CRLF → match één unieke regel.
Zie [[pecker-me22-aanvoer-herbouw]] en [[codesys-save-zonder-vragen]].
