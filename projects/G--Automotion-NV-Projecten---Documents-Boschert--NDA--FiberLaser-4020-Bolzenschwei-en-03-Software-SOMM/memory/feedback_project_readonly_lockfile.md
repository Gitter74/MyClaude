---
name: feedback-project-readonly-lockfile
description: "Project opent [Read-only] in Machine Expert = lock-bestand .project.~u; nooit met FileShare.None testen"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 7b399227-61e3-4513-8b42-506e90e53b40
  modified: 2026-07-23T15:58:30.418Z
---

Machine Expert opent een project **[Read-only]** wanneer het bij het openen geen exclusieve
schrijftoegang tot `<naam>.project` krijgt, of wanneer er al een lock-bestand
`<naam>.project.~u` naast staat. Dat lock-bestand (44 bytes) bevat gebruikersnaam,
machinenaam en de PID van de instantie die het project open heeft, bv.
`BartGuns / BTO-BG / 8316 / <ticks>`, en wordt periodiek ververst. Bij netjes sluiten
verdwijnt het; na een crash blijft het staan en dan opent elke volgende sessie read-only —
dan moet het handmatig weg.

**Why:** Op 23-07-2026 diagnosticeerde ik read-only eerst verkeerd als een OneDrive-/
hydratieprobleem. Twee valkuilen: (1) het `ReparsePoint`-attribuut blijft bij OneDrive óók
staan nadat een bestand volledig lokaal is — gebruik de vlaggen `FILE_ATTRIBUTE_OFFLINE`
(0x1000) en `RECALL_ON_DATA_ACCESS` (0x400000) om echt te zien of iets nog gehydrateerd moet
worden. (2) Mijn eigen controle `[System.IO.File]::Open($f,'Open','ReadWrite','None')`
blokkeerde het bestand exclusief, precies in het venster waarin Machine Expert het opende —
zeer waarschijnlijk zelf de oorzaak van die read-only-sessie.

**How to apply:** Vóór het openen alleen dit checken, zonder het `.project` te openen:
bestaat er een `*.~u` in de projectmap, draait er al een `LogicBuilder.exe` met een project
in de titelbalk, en staat het ReadOnly-attribuut op het `.project`. **Nooit** een
write-/lock-test met `FileShare.None` op een `.project` doen; wil je toch lezen, gebruik
gedeelde toegang. Traag laden is iets anders: meet CPU- en IO-delta van `LogicBuilder.exe` —
is er ~0 MB disk-IO en continu CPU, dan is het precompile-rekenwerk (na een Save As duurde
dat ~2 min met bevroren UI) en geen storage- of syncprobleem.
