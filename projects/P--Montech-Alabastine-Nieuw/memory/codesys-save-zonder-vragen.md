---
name: codesys-save-zonder-vragen
description: Niet vragen om SaveProject; gewoon opslaan na een schone compile
metadata: 
  node_type: memory
  type: feedback
  originSessionId: ec17b838-7c96-4b53-ac36-517efd99e893
---

Bij CODESYS-werk: **niet vragen** of ik `SaveProject` mag uitvoeren. Voer de save gewoon uit zodra een gevraagde wijziging schoon compileert.

**Why:** de gebruiker (bart) vond de herhaalde "wil je dat ik opslaan?"-vragen overbodig.

**How to apply:** na een succesvolle `Compile` (filter errors) van een gevraagde aanpassing → meteen `mcp__CodesysServer__SaveProject` uitvoeren, zonder te vragen. Downloaden/online-change blijft de gebruiker zelf doen. Sluit aan op [[pecker-me22-aanvoer-herbouw]] en de skill `codesys-programming`.
