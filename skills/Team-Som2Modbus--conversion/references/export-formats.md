# De HMI-importbestanden (VJD en EOTE)

Beide worden gemaakt door `clsConversion_HMI.cs`; de kolomnamen komen letterlijk uit een
enum, zodat de kop van het bestand en de vulling van de regels altijd samen lopen.

| | Vijeo Designer | EcoStruxure Operator Terminal Expert |
|---|---|---|
| scheidingsteken | `;` | tab |
| kolomdefinitie | `enumVJDValues` (45 kolommen) | `enumEOTEValues` (79 kolommen) |
| structuurregel | `DDTVariable` | `Variable` |
| lid van een structuur | `SubVariable` | `ChildVariable` |
| stringtype | `String` (ook voor `WSTRING`) | `STRING` / `WSTRING` |
| max. aantal bytes | 100 | 254 |
| bestandsnaam | `<export>_VJDImport.csv` | idem |

## Vijeo Designer — CSV

```
'5.1.0; Vijeo-Designer 6.2.3 CSV output
Type;Name;DataType;DataSource;Dimension;Description;InitialValue;NumofBytes;DataSharing;Alarm;Language1ID;…
```

Daarna één regel per object. De kolommen die Som2Modbus effectief vult:

| Kolom | Waarde |
|---|---|
| `Type` | `Folder`, `Variable`, `ArrayVariable`, `SubVariable` of `DDTVariable` |
| `Name` | volledige naam, punt-gescheiden |
| `DataType` | het VJD-type (zie de tabel onderaan), in hoofdletters |
| `DataSource` | altijd `External` |
| `Dimension` | `0`, of het aantal elementen bij een `ArrayVariable` |
| `NumofBytes` | bij strings: lengte + 1, afgetopt op 100 |
| `DataSharing` | `None` |
| `Language1ID` | `1` |
| `ScanGroup` | de scangroep van de regel; is er geen adres, dan `Internal` |
| `DeviceAddress` | `%MW<woordadres>` |
| `BitNumber` | `X0`/`X8` bij `BOOL`, `X<bitpositie>` bij `BIT` |

Zonder **Use dataTypes** krijgt elke structuurinstantie eerst een `Folder`-regel en heten de
leden vlak: `stMachine.astAxis_0_.xEnable`. Mét **Use dataTypes** komt er per instantie één
`DDTVariable`-regel en zien de namen er uit als `stMachine.astAxis[0].xEnable`.

### Twee grenzen die een conversie kunnen doen mislukken

| Melding | Wat er aan de hand is |
|---|---|
| `<naam> of type 'String' cannot be placed at a BYTE-address` | een `STRING` moet op een **woordgrens** beginnen. Zet het lid vóór de losse `BYTE`/`BOOL`-leden, of vul aan met een `byDummy : BYTE;` zodat de string weer even uitkomt. Dit laat de conversie falen, het is geen waarschuwing |
| `Some indexes of variable '…' have been skipped (since they do not start from 0)` | een **array van structuren binnen een structuur** wordt alleen volledig geëxporteerd als de index bij **0** begint. Bij `ARRAY[1..8] OF ST_Axis` krijgen de elementen onder de startindex adres −1 en verdwijnen ze uit het importbestand. Herschrijf naar `ARRAY[0..7]` |

Een `STRING` langer dan 99 tekens wordt zonder melding als 100 bytes geëxporteerd (de kolom
`NumofBytes` is afgetopt) — in VJD zie je dan een afgeknotte tekst.

## `.VJDDataTypes` — de structuren als echte VJD-datatypes

Enkel met **Use dataTypes**. Naast de CSV komt er een tweede bestand
`<export>.VJDDataTypes` met de typedefinities:

```xml
<typeList>
  <structure name="Structure" isAnonymous="true" typeID="101"> … </structure>   <!-- 101..104: vaste VJD-types -->
  <structure name="ST_Axis" isAnonymous="false" typeID="105">
    <comment></comment>
    <field name="xEnable" type="BOOL">
      <comment></comment>
      <configuredProperties/>
    </field>
    …
  </structure>
  <array name="ARRAY__0__7__OF_ST_Axis" isAnonymous="false" typeID="106" arraySize="8" elementType="105"> … </array>
</typeList>
```

- De typenummering begint bij **105**; 101 t/m 104 zijn vier vaste anonieme structuren die VJD
  zelf nodig heeft.
- De lijst wordt **op diepte gesorteerd (diepste eerst)**, zodat een type altijd gedefinieerd
  is voor het gebruikt wordt.
- Een array krijgt een eigen typenaam `ARRAY__<start>__<eind>__OF_<type>`.
- Een `STRING`-veld krijgt `<configuredProperties><stringNoOfBytes><pvInt>lengte+1</pvInt>…`.

## EOTE — tab-gescheiden

```
sep=	
FileVersion	"2.0"
EcoStruxureOperatorTerminalExpert	"3.4.0"
Project Name	""
Export Date/Time	<datum en uur van de export>
Export Variable Number	0
RowType	Name	Type	ElementType	Dimensions	…
```

Regeltypes (`RowType`): `VariableType` + `StructureElement` voor de typedefinities vooraan,
daarna `Variable` en `ChildVariable` voor de instanties. In tegenstelling tot VJD staan de
typedefinities in hetzelfde bestand als de variabelen.

Bij EOTE wordt de naam gesplitst: het laatste stuk komt in `Name`, de rest in `FolderName`.
Het adres gaat naar `Address` (`%MW<n>`), de scangroep naar `Source`.

## Typevertaling PLC → HMI

`GetVJDType` in `clsConversion_HMI.cs`:

| PLC | HMI |
|---|---|
| `BIT` | `BOOL` |
| `BYTE` | `INT` |
| `WORD` | `UINT` |
| `DWORD`, `DATE`, `TIME`, `DATE_AND_TIME` | `UDINT` |
| `STRING` | `String` (VJD) / `STRING` (EOTE) |
| `WSTRING` | `String` (VJD, aantal bytes × 2) / `WSTRING` (EOTE) |
| de rest | ongewijzigd |

Een enumeratie wordt vervangen door haar onderliggende basistype.
