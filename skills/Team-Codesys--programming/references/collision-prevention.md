# Botsingen voorkomen — handshakes + "Safe to move" (Automotion Coding Standards V6.0, §7)

Lees dit wanneer je code schrijft of nakijkt voor units die mechanisch in elkaars ruimte kunnen
komen (robot boven een band, twee assen in dezelfde zone, cilinder in de baan van een grijper), of
wanneer een SafeToMove-fout onderzocht moet worden.

## Basis: twee onafhankelijke lagen

Doel: de machine mag zichzelf niet beschadigen.

1. **De cyclus zelf is veilig** door correcte handshakes tussen modules die mechanisch interfereren.
   - Het standaardgedrag van de machine moet altijd garanderen dat ze zichzelf niet beschadigt.
   - Gebruik **init-stappen** om vanuit elke mechanische situatie naar een stabiele opstartsituatie te gaan.
   - Wissel `xDoInit` / `xInitDone` uit bij het opstarten tussen modules die mechanisch interfereren.
   - **In de init altijd weg van het gevaar bewegen, nooit ernaartoe.**
   - Moet een module in de gevarenzone van een andere, regel dat met een gesynchroniseerde handshake:
     `Execute – ExecuteDone`-stijl (zie `communication-handshake.md`) of `RequestEnter – RequestEnterGranted`-stijl.
2. **Een tweede, onafhankelijk "Safe to move"-mechanisme** op basis van positie en/of beweging van
   componenten (robots, motoren, cilinders).
   - Voorkomt een botsing als de normale cyclus faalt.
   - Mag **nooit** triggeren, behalve bij manueel bewegen door een gebruiker of bij een bug in de cyclus.
   - De twee lagen zijn **onafhankelijk** en steunen niet op elkaar.
   - Triggert het: de betrokken modules stoppen en er komt een fout. Daarna de situatie evalueren en
     de software aanpassen, of — bij manuele beweging — de gebruiker instrueren.
   - Het dient om machineschade te voorkomen, niet noodzakelijk om productkwaliteit te garanderen.

## Safe to move

- Elke unit is verantwoordelijk dat **geen van zijn eigen componenten** iets beschadigt tijdens het bewegen.
- **In** een gevaarlijke zone/situatie **zijn** mag. **Bewegen** in een gevaarlijke zone/situatie niet.
- Werkwijze:
  1. Bepaal de zones waar een botsing tussen componenten kan gebeuren.
  2. Bepaal per zone en per component de gevaarlijke situaties.
  3. Bepaal wanneer een component in die zone beweegt.
  4. Geef een exception als een component beweegt in een zone waar de situatie gevaarlijk is.
- Delen twee modules een gevarenzone, dan stuurt elk een **`xSafeToMove`** naar de andere:
  - A → B `xSafeToMove=TRUE`: componenten van B mogen veilig bewegen in de gedeelde zone.
  - A → B `xSafeToMove=FALSE`: **geen** component van B mag **bewegen** in de gedeelde zone
    (ze mogen er wel aanwezig zijn).
- Zolang een component niet beweegt, kan hij geen safe-to-move-exception veroorzaken.

### Voorbeeld: robot (module A) boven een band (module B)

- Robot dicht bij de band → de band mag niet bewegen.
- Band beweegt → de robot mag niet dicht bij de band komen.
- `xSafeToMove` A → B `:=` robotpositie is weg van de band.
- `xSafeToMove` B → A `:=` band beweegt niet.
- **A** geeft een exception als: robot beweegt **AND** robot dicht bij de band **AND** `xSafeToMove` van B is FALSE.
- **B** geeft een exception als: band beweegt **AND** `xSafeToMove` van A is FALSE.
- Staat de robot stil dicht bij de band en begint de band te bewegen, dan triggert **module B**, niet A.

### Praktisch

- Soms mag in een init-stap een beperkte "onveilige" beweging om na een safe-to-move-fout te kunnen
  herstarten (bv. motor beweegt negatief uit de gevarenzone in stap 210).
- Soms kan de machine niet automatisch herstarten en is manuele tussenkomst nodig (om meer schade te
  voorkomen, of omdat de machine niet kan weten wat veilig is).
- `xSafeToMove`-signalen zitten meestal in de **communicatiestructuren** tussen de twee modules.
- Alle safe-to-move-code van een module staat samen in een actie **`SafeToMove`**, aangeroepen vanuit
  de **`Logic`**-actie van de module. (Het document spelt het "SaveToMove"; `SafeToMove` is de juiste naam.)
- **Schrijf de SafeToMove-code vóór de eerste opstart van de machine.**
