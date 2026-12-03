# De gegenereerde C#-koppeling

Bij uitvoertype **C# code** worden losse `.cs`-bestanden in de uitvoermap geschreven; bij
**C# library** gaat dezelfde broncode meteen door `CSharpCodeProvider` en komt er één DLL uit.
In beide gevallen heeft het resultaat **`ControllerComm.dll`** nodig
(zie de skill `Team-C#-Automotion-libs--catalog`), en met *JSON serializable* ook
`Newtonsoft.Json.dll`.

## Namen

| Wat | Klassenaam | Bestand |
|---|---|---|
| hoofdobject | `<Object name>` (standaard `PCComm`), erft van `class_ControllerCommunication` | `SOMM_<Object name>.cs` |
| structuur | `SOMM_<StructNaam>` | `SOMM_<StructNaam>.cs` |
| array | `SOMM_ARRAY_OF_<Type>`, meerdimensionaal `…_x<N>` | idem |
| enumeratie | `<EnumNaam>` + `<EnumNaam>_ext` (extension methods) | `SOMM_<EnumNaam>.cs` |
| basis | `SOMM_Interfaces.cs` (`SOMM_IArray`, `SOMM_IData`), `SOMM_BaseAddress.cs` | |

De namespace is `SOMM.<Name space>`, of `SOMM.Communication` als je het veld leeg laat.

## Het hoofdobject

```csharp
public partial class PCComm : class_ControllerCommunication
{
    public SOMM_ST_MachineData stMachineData { get; set; }
    public SOMM_ARRAY_OF_ST_Axis astAxis { get; set; }

    public PCComm() { … }
    public PCComm(class_ControllerCommunication Comm) { … }
    public PCComm(class_ControllerCommunication Comm, Int16 UnitID) { … }
}
```

Drie constructors: zonder argument (het object is zelf de communicatie), met een bestaand
`class_ControllerCommunication`, en met daarbij een unit-id die de per-variabele `UnitID`
overschrijft.

Elke constructor doet twee dingen per variabele:

```csharp
stMachineData = new SOMM_ST_MachineData();
stMachineData.BaseAddress = new ST_BaseAddress(){ ID = ++Comm.ID, Address = 1000, UnitID = -1 };
stMachineData.SetComm(Comm);
…
Comm.AddVariableRange(stMachineData.BaseAddress.ID, stMachineData.BaseAddress.UnitID,
                      stMachineData.BaseAddress.Address, stMachineData.Size, true, true);
```

`AddVariableRange(id, unitID, adres, aantalWoorden, autoRead, autoWrite)` is wat de
onderliggende laag laat pollen en schrijven. `autoRead`/`autoWrite` komen recht uit de opties
`Read=`/`Write=` van de invoerregel.

## Een structuurklasse

```csharp
public partial class SOMM_ST_Axis : SOMM_IData          // of : SOMM_<Parent>, SOMM_IData bij EXTENDS
{
    public SOMM_ST_Axis()          { … Size = <aantal woorden>; }
    public void SetComm(class_ControllerCommunication ComObject) { … }

    [Browsable(false)] public ST_BaseAddress BaseAddress { get; set; }   // zet ook alle kinderen door
    [Browsable(false)] public int Size { get; private set; }
    [Browsable(false)] public ET_ReadType  ReadType  { get; set; }
    [Browsable(false)] public ET_WriteType WriteType { get; set; }

    [PLCInfo("BOOL")]
    public bool xEnable {
        get { return ControllerComm.GetValue_Boolean(UnitID, Address, Offset + _xenable); }
        set { ControllerComm.SetValue_Boolean(UnitID, Address, Offset + _xenable, value); }
    }
}
```

Kernpunten:

- **Elke property leest en schrijft rechtstreeks naar de lijn.** Er wordt niets lokaal
  gecachet — enkel zolang `ControllerComm` nog `null` is, wordt de laatst gezette waarde in een
  privéveld bijgehouden.
- **`BaseAddress` is de motor.** Zet je hem op de hoofdstructuur, dan schuift de setter
  recursief alle geneste structuren, arrays en enumeraties naar hun juiste adres+bitoffset
  (`value.Clone(woordoffset, bitoffset)`).
- **`Size`** is de grootte in **woorden** en is wat `AddVariableRange` doorkrijgt.
- **`[PLCInfo("<PLC-type>"[, lengte])]`** hangt aan elke eenvoudige property, zodat een
  PC-programma via reflectie kan zien welk IEC-type erachter zit.

### ReadType / WriteType

Per structuurinstantie in te stellen, en aan te passen tijdens de werking:

| `ET_ReadType` | |
|---|---|
| `Continuous` | de structuur wordt doorlopend gelezen (standaard) |
| `ReadOnce` | één keer lezen, daarna zet de laag zichzelf op `None` |
| `None` | niet lezen |

| `ET_WriteType` | |
|---|---|
| `UpdateOnChange` | elke variabele wordt apart geschreven zodra ze wijzigt (standaard) |
| `WriteOnce` | de volledige structuur wordt één keer geschreven, daarna `None` |
| `None` | niet schrijven |

Ze staan door naar `ControllerComm.get_ReadType(id)` / `set_ReadType(id, …)` — het `id` is het
`BaseAddress.ID` dat in de constructor werd toegekend.

## Arrays

Een array wordt een eigen klasse met een indexer:

```csharp
public partial class SOMM_ARRAY_OF_ST_Axis : SOMM_IArray
{
    public int[] Min { get; }  public int[] Max { get; }  public int[] Count { get; }
    public int Dimensions { get; }  public int Size { get; }
    public SOMM_ST_Axis this[int Index1] { get { … } }
}
```

- De echte PLC-grenzen blijven bewaard in `Min`/`Max`; een index buiten de grenzen wordt
  **afgekapt**, niet gegooid als exception.

> ⚠️ **`Min` / `Max` / `Count` / `Size` betekenen vier verschillende dingen.** Wil je de
> **hoogste geldige index**, neem `Max[0]`. `Count[0]` is `Max-Min+1`, dus het **aantal
> elementen** — gelijk aan `Max[0]` bij een array die op 1 begint, en één te weinig bij een
> array die op 0 begint. `Size` is de grootte in **Modbus-woorden**, dus bij een
> `ARRAY[1..15] OF UDINT` is dat 30, niet 15.
>
> Dat het afkappen geen exception geeft maakt dit extra verraderlijk: een lus tot `Size` loopt
> gewoon door en schrijft telkens weer het **laatste** element, zonder dat iets stukgaat.
> Gebruik dus `Max[0]` als bovengrens, en zet die op één plaats in een eigen property in plaats
> van hem overal opnieuw uit te schrijven — zo volgt het PC-programma de PLC-constante vanzelf.
- Bij een array van een basistype leest/schrijft de indexer meteen (`get` én `set`); bij een
  array van structuren geeft de indexer het onderliggende object terug (enkel `get`).
- Meerdimensionale arrays worden intern op één rij gelegd; de indexer neemt evenveel
  argumenten als er dimensies zijn.

## Enumeraties

Naast de `enum` zelf komt er een statische klasse met extension methods op
`class_ControllerCommunication`:

```csharp
ET_Mode m = comm.GetValue_ET_Mode(unitID, adres, bitAdres);
comm.SetValue_ET_Mode(unitID, adres, bitAdres, ET_Mode.Automatic);
```

De vertaling gebeurt met een `switch` over de letterlijke waarden; een onbekende waarde valt
terug op het **eerste** enum-item.

## Interfaces

Twee vinkjes die samenwerken, bedoeld om een PC-programma tegen een vaste interface te laten
compileren terwijl de PLC-structuur nog evolueert:

1. **Create interface** → genereert `ITF_*.cs`-bestanden plus `<Object name>.itfxml`
   (een XML-beschrijving van alle interfaces en hun leden).
2. **Implement interface :** → wijs dat `.itfxml` aan bij een volgende generatie. De klassen
   krijgen dan `: ITF_…` erbij, en voor elk interfacelid dat in de nieuwe PLC-structuur níét
   meer bestaat wordt een **`_Dummy`-klasse** gegenereerd met gewone `get;set;`-properties, die
   nergens naar de lijn schrijft. Zo blijft het PC-programma compileren.

## Het resultaat inpassen in een PC-programma

Zoals het in `R:\Projects\<Klant>\CU_Master` gebeurt — het volledige geval staat in
[voorbeeld-cu-master.md](voorbeeld-cu-master.md).

- **Bind op `OnCommunicationReinitialisation`, niet één keer bij het opstarten.** PD3Control
  geeft bij elke herinitialisatie een nieuw `class_ControllerCommunication` door; daarop bouw
  je het hoofdobject opnieuw op:
  ```csharp
  Pd3Control.OnCommunicationReinitialisation += comm => { Plc = new PLC(comm); };
  ```
  Het veld begint op een parameterloze `new PLC()`, zodat het programma ook zonder verbinding
  werkt. Zie ook de skill `Team-C#-Automotion-libs--catalog`.
- **Alle gegenereerde klassen zijn `partial`.** Eigen logica zet je in een eigen map, als
  extension methods of als tweede deel van de partial class — die overleeft een hergeneratie,
  code die je ín een `SOMM_*.cs` schrijft niet.
- **Een klassiek (niet-SDK) csproj somt elk bestand apart op.** Een nieuwe structuur levert een
  nieuw `SOMM_*.cs` op dat je zelf aan het project moet toevoegen; een verdwenen structuur laat
  een oud bestand achter dat blijft meecompileren zolang je *Empty directory first* uit laat
  staan.

## JSON serializable

Zet `[JsonProperty]` op de gegevens die bewaard moeten worden (`Min`, `Max`, `Dimensions`,
`Length`, en bij arrays een privé `values`-property die de hele reeks in één keer leest of
schrijft) en `[JsonIgnore]` op de communicatie-eigenschappen (`BaseAddress`, `Size`,
`ReadType`, `WriteType`, `Count`). Daarmee kan een structuur als los object bewaard en weer
ingeladen worden zonder verbinding:

```csharp
PLC jsonPLC = new PLC();                               // parameterloos → geen ControllerComm
JsonConvert.PopulateObject(json, jsonPLC.G_stMachine); // vult de interne velden, schrijft niets naar de lijn
```

Dat werkt precies omdat elke property terugvalt op haar privéveld zolang `ControllerComm`
`null` is.
