---
name: project-translation-table-too-small-52301
description: 52301 vertaaltabel (AUT_Translation Gp_uiMaxNrOfLanguageFileLines=1500) te klein voor Fiber+Common+Loader (1892 nodig); G_awsTranslationList ~447 kB ongebruikt
metadata:
  node_type: memory
  type: project
  originSessionId: a1d7316f-87a9-47df-b0e8-ace4a99c3536
  modified: 2026-11-18T11:01:29.856Z
---

Analyse 18-11-2026 (online gelezen op 52301): Gp_uiMaxNrOfLanguageFileLines=1500 (gezet via GVL zzzzzz_SpecificGPL.GPL_Translation_Boschert),
q_dwMaxID=1500, G_dwOffsetTransC=1304, G_dwOffsetTransP=1500 → Common-ID's >196 en alle Loader-teksten (FC_TransP) vallen weg.
Nodig: 1304+376+211+1 = 1892 (bestanden in BOSHERT_LaserMachine\bin\Debug\languages, 17-11-2026).

- ProcessReadLine dropt ID's boven de grens stil (uiOutOfBoundID, geen output); q_dwMaxID telt ze NIET mee — de skill plc-teksten-vertalen (§6 "afgeleid") zegt het omgekeerde.
- Project gebruikt alleen xWString=FALSE → GVL G_awsTranslationList (1500×298 B ≈ 447 kB) is pure verspilling; FB_TranslationManager zelf heeft maar ~8 kB overbodig (9 ongebruikte ST_LanguageInfo, wsLine WSTRING(2000), listeners, sError).
- sFileName is STRING(80) terwijl sLanguageFilename STRING(255) + dir → stille afkapping mogelijk.

**Why:** gebruiker vermoedde dat FB_TranslationManager te veel reserveert; echte winst zit in de GVL, en de tabel is functioneel te klein.
**How to apply:** bij vertaalwerk/library-wijziging eerst tabelgrootte ≥ som hoogste ID's checken; nog niets aangepast. Zie [[project-diagnose-uitbreiding-52301]].
