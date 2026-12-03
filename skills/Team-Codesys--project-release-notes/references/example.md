# Voorbeeld: index en één overgangsbestand

Verzonnen project `MyMachine`, twee controllers (`LMC_A`, `LMC_B`). Zo ziet de map eruit:

```
MyMachine_1.0.0.3.project
MyMachine_1.0.0.4.project
ReleaseNotes_MyMachine.md                    ← index
ReleaseNotes_MyMachine_1.0.0.3_to_1.0.0.4.md ← één bestand per overgang
_ChangeReports\MyMachine_1.0.0.3_to_1.0.0.4.md
```

## Index — `ReleaseNotes_MyMachine.md`

```markdown
# MyMachine — release notes

Eén bestand per versie-overgang hiernaast; het change report (git-stijl diff) staat in
`_ChangeReports\`. Gemaakt met `me_compare.py` (skill Team-Codesys--project-release-notes).

| versie | datum | in het kort | notes |
|---|---|---|---|
| 1.0.0.4 | 2026-09-02 | homing op één plaats, sercos-taak LMC_B 25 ms, fix wissen receptbuffer | [→](ReleaseNotes_MyMachine_1.0.0.3_to_1.0.0.4.md) |
| 1.0.0.3 | 2026-08-14 | … | [→](ReleaseNotes_MyMachine_1.0.0.2_to_1.0.0.3.md) |

Wat het report niet ziet: tekstlijsten/vertalingen, symbol configuration.
```

## Overgang — `ReleaseNotes_MyMachine_1.0.0.3_to_1.0.0.4.md`

```markdown
# MyMachine 1.0.0.4 — wat er veranderde t.o.v. 1.0.0.3

2026-09-02 · change report: `_ChangeReports\MyMachine_1.0.0.3_to_1.0.0.4.md`

## Homingparameters staan op één plaats
De homingsnelheden werden in 1.0.0.3 op twee plaatsen gezet: als startwaarde in `Init_<as>.Homing`
én elke cyclus overschreven door `PRG_Homing`. De waarden in `Init_<as>` zijn nu gelijk aan wat
`PRG_Homing` oplegde, en de overschrijving is weg. **De machine homet identiek**; wie een
homingwaarde wil aanpassen, doet dat voortaan enkel in `Init_<as>`.

## Sercos-taak van LMC_B van 10 naar 25 ms
Waarom: de cyclus van LMC_B liep tegen zijn watchdog bij volle belasting. LMC_A blijft op 10 ms.

| controller | taak | 1.0.0.3 | 1.0.0.4 |
|---|---|---|---|
| LMC_A | Sercos | 10 ms | 10 ms |
| LMC_B | Sercos | 10 ms | 25 ms |

Let op: alles wat in de Sercos-taak van LMC_B tijd telt in cycli, loopt nu 2,5× trager per cyclus.

## Bugfix: receptbuffer werd maar half gewist
Symptoom: na "nieuw recept" bleven oude waarden staan vanaf het tweede veld. Oorzaak: `SysMemSet`
kreeg `SIZEOF(pRecipe)` (4 bytes, de pointer) in plaats van `SIZEOF(pRecipe^)` (de structuur).

## Administratie
- Projectnaam / property `Project` → 1.0.0.4.
- POU `ReleaseNotes`, toe te voegen entry:
  `1.0.0.4: Homing parameters set in one place; LMC_B sercos task 25 ms; fix clearing recipe buffer.`

## Wat niet veranderde
Libraries, I/O-mapping, visualisaties.
```
