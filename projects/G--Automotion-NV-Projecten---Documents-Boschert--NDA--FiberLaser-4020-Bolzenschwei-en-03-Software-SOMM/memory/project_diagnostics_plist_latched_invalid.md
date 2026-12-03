---
name: diagnostics-plist-latched-invalid
description: "FB_Diagnostics-lib latcht 'invalid structure' als i_stDiagnostics.pList één cyclus 0 is; wordt nooit gereset. pExtended=0 is toegestaan."
metadata: 
  node_type: memory
  type: project
  originSessionId: 81f45913-ee23-4dc1-87b7-13db010ff999
---

De library `FB_Diagnostics` heeft een bug: zodra `i_stDiagnostics.pList` **één PLC-cyclus 0 (null)** is, zet de FB een "invalid structure"-fout die **daarna nooit meer gereset wordt**, ook al is `pList` de volgende cyclus weer geldig. De fout blijft dus kleven.

Belangrijk: **`pExtended` mag 0 zijn** — dat is NIET de oorzaak van "invalid" (een eerdere diagnose in die richting was fout). `pExtended`/scroll-buffer is optioneel.

Concreet in dit project: in `FB_Main.AxisCall` worden de as-FB's `G_afbAxis[i]` aangeroepen (`G_afbAxis[i](…)`) en pas **daarna** krijgt `G_afbAxis[i].i_stDiagnostics.pList := ADR(aastDiagnostics[i,1])` (+ `uiListSize`) een waarde. Daardoor draait de as-FB in de **eerste cyclus** met `pList=0` → die ene lage cyclus triggert de latch in de lib → de asblokken tonen blijvend "i_stDiagnostics structure invalid".

**Why:** het is een sticky/gelatchte foutvlag in de lib, geen ontbrekende structuur-init. Wie enkel naar de huidige (geldige) `pList`/`pExtended` kijkt, mist de oorzaak, want die ligt in een transiënte 0-waarde één cyclus eerder.

**How to apply:** bij "structure invalid" op diagnostics-kanalen → zoek een plek waar `i_stDiagnostics.pList` één cyclus 0 kan zijn (typisch: `.pList`-toewijzing ná de FB-aanroep, of pas gezet vanaf cyclus 2). Projectzijdige workaround: `pList`/`uiListSize` **vóór** de FB-aanroep toewijzen zodat `pList` nooit 0 is. Echte fix hoort in de lib: de invalid-flag resetten zodra `pList` weer geldig is. Zie ook [[st-globalcmd-all-index-fix]] (PRG_GlobalCmd / as-diagnostics context).
