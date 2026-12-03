---
name: feedback-meld-direct-geen-online-zicht
description: "Bij vragen over live PLC-waarden eerst controleren of online meekijken kan; zo niet, dat METEEN zeggen, geen giswerk"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 94ae5903-4b76-4d3c-b771-b9572d53cf22
  modified: 2026-10-08T07:36:48.135Z
---

Kan je niet online meekijken (geen MCP-instantie, GetOnlineState/ReadVariables faalt, boschert-MCP ECONNREFUSED), zeg dat in de eerste zin en geef geen afgeleide waarde van een live variabele.

**Why:** bij de vraag "wat is PCComm.Stat.sError" gaf ik eerst uitgebreide code/DiagViewer-analyse en vermeldde pas achteraf dat GetOnlineState faalde; de gebruiker wil dat direct weten en geen giswerk.

**How to apply:** eerst online-check, dan pas analyse; staat vastgelegd als Stap 0 in skill `Boschert-LaserMachine--vraag-beantwoorden`. Zie ook [[reference_addtolist2_diagnostics]].
