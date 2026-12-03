# CommonToolsLibrary

Kleine, veelgebruikte bouwstenen. Vier stukken die je overal terugziet:

### `MyConvert` — getalconversie met de juiste decimaal

`MyConvert.ToDouble(string)` bepaalt éénmalig het decimaalteken van het besturings­systeem
(`GetDecimalChar()` probeert `"1.2"` en dan `"1,2"`) en vervangt het ándere teken vóór
het parsen. Daardoor werken **punt én komma** in importbestanden. Er is geen
ondersteuning voor duizendtalscheiding.

### `ObjectSettings2` — schermen binden zonder code

Loopt een controlboom af en gebruikt de **`Tag` van elk control als propertypad** in
een object:

```csharp
control.Tag = "stBase.stMachine.stLineComm.xEnable";
objectSettings.GetSettings(this, plc.stEditConfiguration);   // object → scherm
objectSettings.PutSettings(this, plc.stEditConfiguration);   // scherm → object
```

Attributen om het gedrag te sturen: `AlwaysIncludeInObjectSettings`, `DontSave`,
`SaveCondition`, `SaveAs`, `SaveStaticFields`, `ObjectComparisonPrimaryKeyAttribute`.
`TagsToControlsText()` zet de tags als tekst in de controls — handig bij het opzetten
van een scherm.

### `LoadSaveObjects` / `LoadSaveData<T>` / `LoadSaveDataJSON<T>`

Objecten naar bestand en terug (XML of JSON), met `ShortNameBinder` en
`PrivateResolver` om serialisatie te laten werken over assembly-grenzen en op private
velden.

### Timers en de rest

`TOn` / `TOnOff` / `TRIG` — PLC-achtige timers in C# (`TOn(10)` = 10 seconden;
`Time` rekent intern in ms). `TimeMeasurement`, `DrawLib` / `DrawLib2` / `DrawLibXY`,
`Area`, `Point`, `Settings`, `DisplayResolutionItem`, en `Tools.ApplicationPath`.
