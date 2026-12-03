# remove-unused-variables — ongebruikte variabelen opruimen

Zoekt de variabelen die een POU **declareert maar nergens vermeldt**, haalt ze uit de
declaratie en bewaart ze als commentaar onderaan diezelfde declaratie.

```
FUNCTION_BLOCK FB_Motor            FUNCTION_BLOCK FB_Motor
VAR                                VAR
    iState  : INT;                     iState : INT;
    xOrphan : BOOL;      ──▶       END_VAR
END_VAR
                                   // --- removed by unusedvars 2026-08-01 12:00: not used, kept here in case they are ---
                                   // xOrphan : BOOL;
```

`Tools/remove-unused-variables/unusedvars.exe`, een .NET 8-programma dat puur op tekst
werkt. Het pad is **relatief** tegenover de `Tools/`-basismap: haal het absolute
basispad uit je eigen (persoonlijke/globale) config, zoek er niet schijf-breed naar.

## De scope bepaalt het antwoord — geef álle bodies mee

Een variabele wordt enkel getoetst aan de code die jíj meegeeft, gegroepeerd in
**scopes**:

| Declaratie | Wordt getoetst aan |
|---|---|
| De locals van een POU | de body van de POU **én** elke actie, methode, transitie en property-accessor eronder — een local is daar overal zichtbaar |
| De locals van een methode / property-accessor | enkel die ene body; die locals bestaan nergens anders |

De rechterkant van een declaratie telt óók als code, dus
`arr : ARRAY[0..gc_Size] OF INT;` houdt `gc_Size` in leven.

**Vergeet je een body, dan wordt een gebruikte variabele als ongebruikt gerapporteerd.**
`mcp__CodesysServer__GetCode` op de POU geeft de POU én zijn acties, methodes en
properties in één aanroep — gebruik dat en geef alles mee.

## Wat er nooit weggaat

Omdat "hier niet gebruikt" niet bewijst dat iets nergens gebruikt wordt:

| Blijft staan | Waarom |
|---|---|
| `VAR_INPUT`, `VAR_OUTPUT`, `VAR_IN_OUT` | de call-interface — er een weghalen wijzigt de signatuur en breekt elke aanroeper |
| `VAR_GLOBAL`, `VAR_EXTERNAL`, `VAR_CONFIG` | ver buiten dit object zichtbaar |
| alles met een `{attribute …}`-pragma | die pragma staat er meestal net om de variabele bloot te stellen aan een symbolconfiguratie, een visualisatie of persistentie |
| een naam die zijn regel deelt met een gebruikte (`a, b : INT;`) | de regel wissen zou de levende variabele meenemen |
| namen die je met `--keep` meegeeft | jouw keuze |

> ⚠️ **De analyse ziet enkel de teksten die ze krijgt.** In CODESYS is een local van een
> functieblok ook bereikbaar van buitenaf via het instantiepad (`fbInst.myLocal`), vanuit
> een visualisatie of via een symbolconfiguratie — dat kan deze tool onmogelijk zien.
> Net daarom blijven de verwijderde declaraties als commentaar staan: **laat de gebruiker
> het resultaat nakijken voor het naar de machine gaat.**

Identifiers worden case-ongevoelig op de hele naam gematcht, en een identifier vlak na
een `.` telt niet mee: in `stMotor.xEnable` gebruikt de code `stMotor`, terwijl
`xEnable` een member van die struct is en niets zegt over een local met dezelfde naam.
Commentaar, stringliterals en getypeerde literals (`T#5S`, `16#FF`) worden overgeslagen.

## Aanroepen

```
unusedvars --in <job.json> --out <result.json>
unusedvars --decl <declaration.st> --code <body.st> [--code <more.st> …] [--out <declaration.st>]
```

| Optie | Betekenis |
|---|---|
| `--decl <bestand>` | de declaratie die opgekuist moet worden |
| `--code <bestand>` | code waarin de variabelen mogen voorkomen. **Herhaalbaar** — geef de POU-body én elke actie/methode/accessor mee |
| `--keep <naam>` | deze variabele nooit verwijderen. Herhaalbaar |
| `--no-comment` | de verwijderde declaraties niet als commentaar bewaren |
| `--plan` | rapporteer wat eruit zou gaan; schrijf geen nieuwe declaratie |

Exit codes: `0` er is iets verwijderd · `1` niets te verwijderen · `2` verkeerde
argumenten of I/O-fout.

## De werkwijze (via de MCP)

1. `mcp__CodesysServer__GetCode(projectName, "FB_Motor")` → de POU met alles eronder.
2. Bouw de job: één scope voor de POU (usage = élke `Code` in de boom) en één scope per
   methode / property-accessor met eigen `Variables` (usage = enkel zijn eigen `Code`).
3. Draai eerst met `"plan": true` als de gebruiker nog niets bevestigd heeft, toon
   `removed`, en vraag akkoord.
4. Draai `unusedvars --in job.json --out result.json` en schrijf elke scope met
   `changed: true` terug via `ChangeCode` / `WriteCode`, dan `Compile`, en pas na
   bevestiging `SaveProject`.
5. **Meld ook de `kept`-lijst**: die variabelen zijn óók ongebruikt maar bewust blijven
   staan (interface, globals, pragma's). Dat is informatie die de gebruiker nodig heeft.

```json
{
  "plan": false,
  "commentRemoved": true,
  "keep": [ "xKeepMeAnyway" ],
  "scopes": [
    {
      "name": "FB_Motor",
      "declaration": "FUNCTION_BLOCK FB_Motor\nVAR\n…\nEND_VAR\n",
      "usage": [ "<FB_Motor body>", "<Act_Start body>", "<Start method body>", "<Speed.get body>" ]
    },
    {
      "name": "FB_Motor.Start",
      "declaration": "METHOD Start : BOOL\nVAR\n…\nEND_VAR\n",
      "usage": [ "<Start method body>" ]
    }
  ]
}
```

Het resultaat houdt de scopes **in dezelfde volgorde**, dus je kunt ze op index koppelen:

```json
{
  "success": true,
  "message": "Removed 3 unused variable(s) from 2 declaration(s).",
  "scopes": [
    {
      "name": "FB_Motor",
      "changed": true,
      "result": "<de opgekuiste declaratie>",
      "removed": [ { "name": "xOrphan", "block": "VAR", "text": "xOrphan : BOOL;" } ],
      "kept":    [ { "name": "xNeverUsedInput", "block": "VAR_INPUT", "reason": "VAR_INPUT — part of the interface …" } ]
    }
  ]
}
```

Voor een snelle blik op één POU volstaat de platte modus:

```bash
unusedvars --decl decl.st --code body.st --code method1.st --plan
```

## Combineren

Draai daarna gerust `lineoutvars` over dezelfde declaratie om ze opnieuw uit te lijnen —
zie [line-out-variables.md](line-out-variables.md). Het commentaarblok met de
verwijderde variabelen blijft onderaan staan (enkel de lege regel ervoor valt weg);
nagegaan met beide tools na elkaar.

Implementatiedetails, bouwen en de Machine Expert-plugin (Automotion → Remove unused
variables): `Tools/remove-unused-variables/README.md`.
Overzicht van alle tools: [[Team-Codesys--tools]].
