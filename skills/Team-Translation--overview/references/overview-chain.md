# De keten van code tot machine, en wat `zu` is

## De keten

```
  ST-code (Machine Expert)                     C#-code (Visual Studio)
          │                                             │
          │ AUT_TranslationHelper                       │ AUT_TranslationHelper_C
          │  • literals → FC_TRANS(id,'tekst')          │  • literals → UIStrings.<sleutel>
          │  • export brontekstlijst  ID;tekst          │  • genereert UIStrings(.zu).resx
          ▼                                             ▼
   <naam>.plc.txt  ────────►  Languages\zu\  ◄────────  <assembly>.resources.dll
                                    │                    (uit UIStrings.zu.resx bij het bouwen)
                                    │
                                    │  TranslationManager
                                    │   • leest alle talen naast elkaar in één raster
                                    │   • Excel naar/van de vertaler
                                    │   • schrijft per bundle alle talen terug
                                    ▼
                    Languages\de\  Languages\fr\  Languages\ru\  …
                       ├── <assembly>.resources.dll   → PC-programma via CurrentUICulture
                       ├── <naam>.plc.txt             → FTP naar de controller
                       └── <code>.png                 → vlagje; zonder dit geen taalkeuze
                                    │
                                    │  het PC-programma zelf (Languages.TransferLanguagesToPlc)
                                    ▼
                      PacDrive:  Languages\<CODE>\<naam>.plc.txt
                                    │
                                    │  FB_TranslationManager (AUT_Translation-library)
                                    ▼
                              vertaalde teksten op de machine
```

Twee dingen die hieruit volgen en die mensen verrassen:

- **De PLC-taalbestanden wonen bij het PC-programma.** Ze staan in dezelfde `Languages\<code>\`-mappen
  als de satellite-DLL's, en het **PC-programma** zet ze via FTP op de controller. Machine
  Expert doet dat niet.
- **De brontekstlijst uit de PLC-tool moet exact de naam krijgen die het PC-programma
  uploadt** — `CU.plc.txt` voor CU-Profi/CU-Master, `Common.plc.txt` + `Combi.plc.txt`
  voor CombiLaser, `Common.plc.txt` + `Fiber.plc.txt` voor de lasermachine. Verkeerde
  naam = de tekst komt nooit op de machine.

## Wat `zu` is

`zu` (Zulu) is een cultuurcode die op geen enkele machine de systeemtaal is. Wij gebruiken
haar in beide werelden als **container voor de originele Engelse teksten**:

- in C#: `UIStrings.zu.resx` is het expliciete default-taalslot, zodat .NET op een Duitse
  of Franse Windows niet stilletjes de computertaal kiest;
- in de Manager: de kolom `zu` is de referentie — blauw, alleen-lezen, altijd bovenaan.

Rood in het raster = de vertaling is nog identiek aan `zu` (dus niet vertaald), oranje =
de sleutel ontbreekt in die taal.
