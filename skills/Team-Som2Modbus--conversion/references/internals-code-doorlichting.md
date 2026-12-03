# Doorlichting van de volledige broncode

Alle ~13.000 regels C# van `R:\Tools\AUT_SOM2Modbus_V2` regel voor regel gelezen (v2.3.5.0).
Dit blad bevat wat die lezing opleverde en wat níet uit de gewone beschrijving van de tool
volgt. Alles hieronder is met bestand + regelnummer terug te vinden; waar iets een gevolg
heeft dat je in de praktijk kan tegenkomen, staat dat erbij.

De opbouw en de gewone werking staan in `internals.md`; het gebruik in
[[Team-Som2Modbus--conversion]].

---

## 1. Alles wordt naast het exe geschreven

Dit is het belangrijkste punt voor de plannen rond **één centrale installatie**.

| Wat | Waar | Wanneer |
|---|---|---|
| `Som2Modbus.xml` (de instellingen) | `ProgramSettings.Save()` → `ApplicationPath` | bij **elke** Convert (`DoConvert`) én bij het sluiten |
| map `Libraries\` | `CheckLibraryPath()` | bij **elke** start, in de constructor van `BaseForm` |
| `SoM2Modbus.lic` | `AutoLicense`, `Application.ExecutablePath` met `.lic` | bij elke licentiecheck |
| `Types2.txt` | `ReadDataTypes()` | aangemaakt als hij ontbreekt |

`ApplicationPath` is telkens `Path.GetDirectoryName(Assembly…CodeBase).Substring(6)` — de map
van het exe, niet een gebruikersmap.

> ⚠️ **Zet je Som2Modbus in `C:\Program Files\…`, dan loopt hij vast.** `File.Create` op een
> niet-schrijfbare map gooit een `UnauthorizedAccessException`, en de try/catch rond de
> conversiestappen staat uitgecommentarieerd (zie §7) — dus dat komt als crash bij de
> gebruiker terecht, niet als foutmelding in het log.
>
> Een centrale installatie kan wel in een map waar iedereen schrijfrechten heeft
> (bv. onder `C:\Automotion\` of een netwerkshare met schrijfrecht). Wil je écht
> `Program Files`, dan moeten eerst deze vier plaatsen naar `%ProgramData%` of `%LocalAppData%`
> verhuizen. Dat is een echte wijziging in de tool, geen instelling.

Let op dat het ME-script hier niets aan verandert: dat geeft met `/LOAD:` een **tweede**
instellingenbestand mee, maar `Som2Modbus.xml` naast het exe wordt daarnaast nog altijd
geschreven.

## 2. De commandoregel wordt in hoofdletters gelezen

`Program.cs` doet `var uAarg = arg.ToUpper()` en knipt de waarde daar vervolgens uit:

```csharp
LoadSettings = uAarg.Substring(search.Length);   // <- HOOFDLETTERS
```

Dus `/LOAD:`, `/EXPORTFILE:` en `/PATH:` leveren **paden in hoofdletters**. Op Windows werkt
dat (paden zijn hoofdletterongevoelig), maar:

- wat `/SAVEONEXIT` terugschrijft gaat naar dat hoofdletterpad;
- een vergelijking van paden elders in een script mislukt als je die niet normaliseert;
- in dialoogtitels en foutmeldingen zie je het pad geschreeuwd staan.

## 3. De adresberekening: drie schrijfwijzen voor dezelfde arraystap

Al bekend was dat de tool voor een array van structuren twee verschillende stapgroottes
hanteert. De volledige lezing legt er een **derde** bloot — de interfacegenerator rekent weer
anders:

| Plaats | Wat er in de gegenereerde code komt |
|---|---|
| `clsConversion_CSharp.cs` ~645 (lid ín een structuur) | `value.Clone(offset/16 + index * item.Array.AddressOffset/16, index * item.Array.AddressOffset%16)` — de **uitgelijnde** stap, bit-exact |
| `clsConversion_CSharp.cs` ~1397 (arrayklasse zelf) | `value.Clone(index * _x[index].Size)` — de **elementgrootte in woorden**, uit de klasse zelf |
| `clsConversion_CSharp _Interfaces.cs` ~690 | `Address = value.Address + offset/16 + index * structSize/16` met een eigen `AdjustAddressOffset`-oproep |

Zolang een element een rond aantal woorden groot is, geven alle drie hetzelfde. Zodra dat niet
zo is, lopen ze uiteen. Dit blijft de eerste kandidaat om echt op te lossen — het
onderzoeksblad legt uit waarom er nog geen bewezen fout is:
[internals-adresberekening-onderzoek.md](internals-adresberekening-onderzoek.md).

## 4. Structuurgrootte: drie afrondingen naast elkaar

Dezelfde `structure.Size` (in bits) wordt op drie plaatsen anders naar woorden/bytes gebracht:

| Plaats | Formule | 17 bits geeft |
|---|---|---|
| gegenereerde C#-klasse, `clsConversion_CSharp.cs` ~547 | `(Size + 8) / 16` | **1** woord |
| overlaptest, `clsConversion.cs` ~125 | `(Size + 15) / 16` | **2** woorden |
| validatiebestanden, `clsConversion_Validation.cs` | `(Size + 7) / 8` | 3 bytes |

De eerste is een afronding op de **dichtstbijzijnde** woordgrens, de tweede naar boven. Omdat
de uitlijning structuurgroottes in de praktijk al op veelvouden van 16 zet, valt dit zelden op
— maar het is een echte tegenspraak: dezelfde structuur is voor de gegenereerde klasse één
woord kleiner dan voor de overlapcontrole.

## 5. Typeresolutie is factorieel duur

`CheckName` (aangeroepen bij **elke** typeopzoeking, en die gebeurt bij elke `.Type`-toegang)
bouwt alle permutaties van de namespaces die aan een object hangen:

```csharp
permutations.GetMultiPermutations(NameSpaces, NameSpaces.Count)
```

| Namespaces | Combinaties per opzoeking |
|---|---|
| 1 | 1 |
| 2 | 4 |
| 3 | 15 |
| 4 | 64 |
| 5 | 325 |

Elk daarvan wordt met `string.Join(".")` tot een string gemaakt en vergeleken. Dat is de
concrete reden dat een conversie van de 70 MB CU-export minuten duurt, en dat het langer duurt
naarmate er meer libraries meegeladen zijn. Wie ooit aan de snelheid wil werken: hier begint
het, niet bij de decoder.

## 6. Het `@TOBITS`-verhaal klopt anders dan het lijkt

Er staan twee tests op `@TOBITS` in de code, en de strengste is dood:

```csharp
// clsConversion_DecodeExportFile.cs:697  — dit is wat effectief werkt
newItem.SetType(data[1].Trim(), comment.ToUpper().Contains("@TOBITS"));

// clsConversion_DecodeExportFile.cs:843  — Options.ToBits wordt NERGENS gelezen
item.Options.ToBits = item.Comment.ToUpper().Contains("//@TOBITS")
                   || item.Comment.StartsWith("@TOBITS");
```

Gevolg: **`@TOBITS` mag in eender welke schrijfwijze en eender waar in het commentaar staan** —
`//@tobits`, `// nog wat tekst @ToBits`, of in een `(* … *)`-blok. Het omzetten naar
`ARRAY[1..n] OF BIT` gebeurt in `SetType`, dat op de losse test werkt.

Voor de `//@`-markering van *Convert Only @* geldt de strenge regel wél, want daar is er maar
één test:

```csharp
item.Options.Include = item.Comment.ToUpper().Contains("//@") || item.Comment.StartsWith("@");
```

`GetNextLine` heeft de `//` al weggeknipt voor het commentaar wordt doorgegeven, dus
`Contains("//@")` kan bij een regelcommentaar nooit waar zijn — alleen `StartsWith("@")` telt.
Daarom moet de `@` de **eerste letter** van het commentaar zijn: `//@` werkt, `// @` niet, en
een blokcommentaar `(*@ … *)` ook niet (het commentaar begint dan met `(*`).

## 7. Wat de foutafhandeling niet doet

- De try/catch rond decoderen, adressen berekenen en genereren staat **uitgecommentarieerd**
  in `BaseForm.DoConvert`. Bewust, om te kunnen debuggen — maar een uitzondering komt daardoor
  als .NET-crashvenster bij de gebruiker.
- `CheckVariableOverlapping` stopt met `return false` zodra één type niet opgelost raakt:
  ```csharp
  IF_PropertySize obj1 = …GetRealType__(…) as IF_PropertySize; if (obj1==null) return false;
  ```
  Eén onbekend type zet dus stilletjes de **hele** overlapcontrole af — en `false` betekent
  hier "geen overlap gevonden", dus je krijgt geen enkele waarschuwing.
- Het foutenlog wordt tweemaal afgekapt op 100 regels (`Math.Min(100, ConversionLog.Count)`).

## 8. Het rasterscherm loopt vast boven 30 variabelen

```csharp
for (var i = 0; i < 30; i++) grid_VarsToConvert.Rows.Add();      // exact 30 rijen
…
for (var i = 0; i < conversion.VariablesToConvert.Count; i++)
    grid_VarsToConvert.Rows[i].Cells[0].Value = …                // i kan > 29 worden
```

`AllowUserToAddRows` staat op `false` (Designer, regel 938), dus er komt geen rij bij.
Met **31 of meer** regels in *Variables to Convert* gooit `Rows[30]` een
`ArgumentOutOfRangeException` — en dat is een crash, geen melding.

Daarbij: `TypeDescription` wordt in `AnalyseVarToConvert` **alleen in de niet-array-tak** gezet.
Een `ARRAY[…] OF …`-regel komt dus met een lege typekolom in het raster en verliest haar type
bij het terugschrijven. Dat is de technische reden achter de waarschuwing in
[[Team-Som2Modbus--conversion]] om array-regels in de tekstweergave te bewerken.

## 9. Grenzen van het VJD-importbestand

Uit `clsConversion_HMI.cs`:

| Grens | Code | Gevolg |
|---|---|---|
| `NumofBytes` afgetopt op **100** (VJD) / 254 (EOTE) | `Math.Min(numOfBytes, 100)` | een `STRING(200)` wordt stil als 100 bytes geëxporteerd |
| een STRING moet op een **woordgrens** liggen | `if (rest != 0)` → fout | `<naam> of type 'String' cannot be placed at a BYTE-address` en de conversie faalt |
| array van structuren binnen een structuur: index moet bij **0** beginnen | `max *= (1+endIndex[i])`, indices onder `startIndex` krijgen adres −1 | `Some indexes of variable '…' have been skipped (since they do not start from 0)` — de elementen verdwijnen uit het importbestand |
| `BOOL` krijgt enkel `:X0` of `:X8` | `if (rest > 0) ":X8" else ":X0"` | een BOOL is 8 bits breed in `Types2.txt`; enkel `BIT` krijgt het echte bitnummer `:X<rest>` |

Het VJD-formaat zelf staat vast op één versie: de kopregel is letterlijk
`'5.1.0; Vijeo-Designer 6.2.3 CSV output`. Het EOTE-bestand meldt `FileVersion "2.0"` /
`EcoStruxureOperatorTerminalExpert "3.4.0"` en zet *Export Variable Number* altijd op `0`.

## 10. Kleinere vondsten

| Vondst | Plaats | Betekenis |
|---|---|---|
| vaste buffer van 100 kB | `clsConversion_CSharp _Interfaces.cs`, `new MemoryStream(new byte[100000])` | een `MemoryStream` op een vaste `byte[]` kan **niet groeien**: bij overschrijding volgt een `NotSupportedException`, geen stille afkapping. De niet-interface-generator gebruikt wél een groeiende stream |
| dode `_<lengte>`-achtervoegsel | `GetVJDDataTypeName(string,int,int,object)` | de test `if (typename.ToUpper() == "STRING")` staat ná de regel die er `ARRAY__…_OF_` voor plakt, dus hij kan nooit waar zijn |
| `Types2.txt` bevat dubbels | `DATE` en `TIME` staan er twee keer in, `DATE_AND_TIME` enkel in het meegeleverde bestand | `GetRealType__` neemt de eerste treffer, dus onschuldig — maar verwijder je `Types2.txt`, dan maakt `ReadDataTypes` een versie **zonder** `DATE_AND_TIME` aan en stopt dat type met oplossen |
| `clsProgramSettings(string)` negeert zijn parameter | `ProgramSettings.cs` | `new clsProgramSettings("Som2Modbus.xml")` in `BaseForm` doet niets; de bestandsnaam staat hardgecodeerd in `Save()` |
| `Save()` schrijft zonder `using` | `ProgramSettings.cs` | `FileStream` wordt met `Close()` afgesloten; gooit de serialisatie ertussenin, dan blijft het bestand open én half geschreven |
| `%MB` deelt door 2 met integerdeling | `AnalyseVarToConvert` | `AT %MB3` wordt woord 1 — het oneven byte gaat verloren zonder melding |
| `clsCreateClasses.cs` telt **2771** regels | — | de skill zei eerder 2945; enkel `FindArrayDimensions` (regel 2070) en het type `stArray` worden nog gebruikt |
| licentie enkel voor de C#-uitvoer | `Cmd_Convert_Click` | VJD en EOTE converteren zonder licentie; C#, C#-DLL en Library niet. De radioknoppen worden in de constructor al verborgen op basis van `AutoLicense.Check()` |

## 11. Wat de gelezen code bevestigt

Ter geruststelling — deze punten uit de bestaande documentatie kloppen na de volledige lezing:

- de zeven `TypeGuid`'s en de manier waarop declaratie/implementatie gescheiden worden;
- het luie datamodel: een type is altijd tekst, `clsData` wordt bij elke toegang opnieuw
  opgebouwd;
- `MarkAsUsed` staat enkel aan tijdens `GenerateAddresses`;
- maximaal 5 arraydimensies (`clsArrayIndices.Dimensions`, waarden buiten 1..5 zetten de
  array op `null`);
- de SoM/SoMM-keuze stuurt niets meer aan;
- de uitlijning gebruikt `Math.Min(…, 32)` als **bovengrens** en verhoogt naar 8 of 16 bij een
  overgang van/naar een structuur; `minOffset = 16` tussen twee EXTENDS-niveaus;
- `/CODESYS` zet de uitlijnbasis vast op 8 bit (`if (Program.Codesys24) maxActualItemSize = 8`).
