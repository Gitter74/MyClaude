---
name: Boschert-LaserMachine--drive-fout-A302-quickstop
description: Betekenis van de Sercos-drivefout "16#A302 : Stop by positive limit switch Parameter _SigLatched" op de FiberLaser/CombiLaser 4020 - dit is GEEN eindschakelaarfout maar een quickstop van de controller via de signalen DQ_Stop (laser/combi-drives) en DQ_Stop_PL (PortalLoader-drives) die op de positieve-limit-ingang van de drives aangesloten zijn. Gebruik deze skill zodra een foutlijst/activeError "A302", "Stop by positive limit switch" of "_SigLatched" toont (bv. op Laser Y, Changer Rotation, Die, PortalX), of als je moet uitleggen waarom meerdere assen tegelijk dezelfde fout geven.
---

# Drivefout 16#A302 = quickstop van de controller

## Betekenis

De melding `<as>: 16#A302 : Stop by positive limit switch Parameter _SigLatched Bit 1` komt van de drive zelf (niet uit de PLC-code; FindInCode vindt de tekst niet). Ondanks de naam gaat het **niet om een echte eindschakelaar**:

- `DQ_Stop` is een uitgang van de controller die aangesloten is op de **positieve-limit-ingang** van de drives van het **laser- en combi-gedeelte**.
- `DQ_Stop_PL` is dezelfde constructie voor de drives van de **PortalLoader**.
- In normale toestand zijn beide **hoog** (veiligheidssignaal).
- Bij een noodsituatie / snelle stop gaat `DQ_Stop` en/of `DQ_Stop_PL` **laag (FALSE)**. De drive ziet dan de positieve limit wegvallen en voert een **quickstop** uit.

**Conclusie: de melding betekent dat er een snelle stop gegeven is.** Er is niets stuk aan de as of de eindschakelaar.

## Gevolgen voor diagnose

- Dezelfde A302 op meerdere assen tegelijk (bv. Laser Y + Changer Rotation + Die) is normaal: al die drives hangen aan hetzelfde `DQ_Stop`-signaal.
- Staan alleen PortalLoader-assen in de lijst, dan is `DQ_Stop_PL` laag gegaan; staan alleen laser/combi-assen erin, dan `DQ_Stop`.
- `_SigLatched` = de drive houdt de fout vast; ze verdwijnt pas na een reset van de drive-fout, ook al is het signaal intussen weer hoog.
- Zoek dus niet naar kabel-/eindschakelaarproblemen, maar naar **waarom de quickstop getriggerd werd**: noodstop, veiligheidskring, deur/interlock, of een PLC-reden die `DQ_Stop`/`DQ_Stop_PL` laag zet. Kijk daarvoor in de PLC waar die uitgangen aangestuurd worden en op welk tijdstip (sTime in `G_stErrorList.astError[n]`) de eerste A302 verscheen.

## Foutlijst uitlezen (online)

`G_stErrorList.astError[n].sError` / `.sTime` (declaratie in `GVL_Program_Variables`). ReadVariables geeft "Ambiguous match" bij meerdere velden in één call of met GVL-prefix: lees één variabele per call, zonder prefix (`G_stErrorList.astError[1].sError`).
