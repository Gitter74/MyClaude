---
name: reference-addtolist2-diagnostics
description: "AddToList2 is het aparte, filterbare diagnosekanaal - waar het staat, wat de signatuur is en welke schrijfregels gelden"
metadata: 
  node_type: memory
  type: reference
  originSessionId: 6a034cfd-ab90-49b1-bf56-7896c5224bdf
  modified: 2026-09-03T12:58:48.084Z
---

`fbDiag.AddToList2(i_sMsg : STRING(299)) : BOOL` staat NIET in de library `AUT_Diagnostics`,
maar in de **project-lokale** `FB_Diagnostics2 EXTENDS FB_Diagnostics`, in de projectmap
`0000000000_ToDo`. De body is één regel: `SUPER^.AddToList(i_sMsg);`.

Gevolg: het is functioneel identiek aan `AddToList()` en komt in dezelfde DiagViewer-stroom
(`G_stDiagnostics` → `PRG_DiagServer` → `FB_DiagServer`). Het bestaat puur om
LLM-/analysegerichte regels achteraf te kunnen scheiden van de operator-tekst.

**Zoeken naar AddToList2 met FindInCode/BatchFindInCode vindt de declaratie niet** — die tools
doorzoeken alleen de Code-sectie, en methodes zonder body vallen weg. Gebruik `GetCode` op de
map/FB zelf.

Schrijfregels die bij deze codebase horen:
- Formaat `'<TAG> <stap>: <wat> | key=value key=value'`, TAG per POU (PL, MAIN, GRIP, CNC, TC, HOME, DOORL/DOORR, SCIS, UC).
- Max 299 tekens — `MergeStringsN` (N=2..8) is de gangbare helper, maar staat als *obsolete*
  gemarkeerd (compilerwaarschuwing; alternatief `fbStringManip.MergeN`).
- **Nooit ongeguard in een cyclische tak**: alleen bij een stapovergang, of achter een
  edge-/change-check. `uiLastStepNr` is géén bruikbare one-shot-guard in PRG_PortalLoader —
  die wordt vóór de CASE al gelijkgezet aan `uiStepNr`; daarvoor is `uiDiagLoggedStep` toegevoegd.
- In POU's zonder eigen `i_stDiagnostics` (bv. [[project-doorlogging-52301]]) eerst
  `IF (G_stDiagnostics.pList<>0)` zetten, anders latcht de lib-bug uit
  [[project_diagnostics_plist_latched_invalid]].
