# Praktijkgeval: CU-machine van een klant — PLC naar PC-programma

Het volledige, werkende voorbeeld van een conversie naar een PC-programma. Alles hieronder
is nagegaan op de echte bestanden.

| | |
|---|---|
| ME-project | `ME2220_CU` (LMC PacDrive), export: `D:\…\<Klant>\CU_Machines\03_Software\ME\ME2220_CU.export` |
| Som2Modbus | twee installaties: `…\03_Software\Som2Modbus V2.3.2_CU` en `…_Common` |
| PC-programma | `R:\Projects\<Klant>\CU_Master` (map `8_Communication`) en `R:\Projects\<Klant>\KLANT_Common_Develop` |

Voor de machine zelf: de persoonlijke projectskill van die machine.

## Eén installatie per doelproject

De instellingen van Som2Modbus staan **naast het exe** (`Som2Modbus.xml`). Wil je vanuit
dezelfde PLC-export naar twee verschillende C#-projecten genereren, dan zet je dus een
**tweede kopie van het programma** in een eigen map. Dat is precies wat hier gebeurt:

| Installatie | Structuren | Hoofdklasse | Uitvoermap |
|---|---|---|---|
| `Som2Modbus V2.3.2_CU` | de CU-specifieke structuren | `PLC` | `R:\Projects\<Klant>\CU_Master\8_Communication` |
| `Som2Modbus V2.3.2_Common` | de gedeelde klantstructuren | `PLC_Common` | `R:\Projects\<Klant>\KLANT_Common_Develop\8_Communication` |

Beide lezen **hetzelfde** `ME2220_CU.export`, beide met uitvoertype **C# code**,
*JSON serializable* aan, *Create interface* uit, namespace leeg (dus `SOMM.Communication`).

## De PLC-kant: `AddDataPointer`, niet `%MW`

In de GVL staan de structuren als **gewone globale variabelen, zonder `AT %MW…`**:

```iecst
VAR_GLOBAL
//CU-machines
    G_stMachine                    : ST_Machine;         //Specific machine settings and status
    G_stActualConfiguration_Comm   : ST_Configuration;   //One direction structure from plc to pc
    G_stIO_Comm                    : ST_IO;              //Copy of G_stIO to report as status to the PC
    G_stIOT_Comm                   : ST_Machine_IOT;
//Common
    G_stErrorList                  : ST_ErrorList;
    …
END_VAR
```

De koppeling gebeurt met **PD3Control**: elke structuur wordt onder een eigen **unit-id**
geregistreerd als datapointer.

```iecst
//201=IO statusses
//250=IO info      -> PD3Control Lib
//254=G_stMachine
//255=PD3Control   -> PD3Control Lib
    PRG_PD3ControlComm.AddDataPointer(201,'',ADR(G_stIO_Comm),                SIZEOF(G_stIO_Comm),0,0);
    PRG_PD3ControlComm.AddDataPointer(202,'',ADR(G_stActualConfiguration_Comm),SIZEOF(G_stActualConfiguration_Comm),0,0);
    PRG_PD3ControlComm.AddDataPointer(203,'',ADR(G_stIOT_Comm),               SIZEOF(G_stIOT_Comm),0,0);
    PRG_PD3ControlComm.AddDataPointer(254,'',ADR(G_stMachine),                SIZEOF(G_stMachine),0,0);
//Common
    PRG_PD3ControlComm.AddDataPointer(100,'',ADR(G_stErrorList),              SIZEOF(G_stErrorList),0,0);
    …
```

> **Daarom staat élke regel in Som2Modbus op `AT %MW0` met een verschillende `UnitId`.**
> Elke unit-id is een eigen adresruimte die op woord 0 begint. Op een M2xx-controller waar de
> structuur wél op een echt `%MW`-adres gelegd wordt, vul je het adres in en gebruik je één
> unit-id — daar is `%MW` de scheiding in plaats van de unit-id.

Wat je moet gelijkhouden: **de unit-id in `AddDataPointer` en de `UnitId=` in de
Som2Modbus-regel**. De reeks 250–255 is voorbehouden aan de PD3Control-library zelf.

## De invoerlijst

`Som2Modbus V2.3.2_CU\Som2Modbus.xml`:

```
G_stMachine                  AT %MW0 : ST_Machine        |Group=MB_HMI UnitId=254
G_stIO_Comm                  AT %MW0 : ST_IO             |Write=0 Group=MB_HMI UnitId=201
G_stActualConfiguration_Comm AT %MW0 : ST_Configuration  |Write=0 Group=MB_HMI UnitId=202
G_stIOT_Comm                 AT %MW0 : ST_Machine_IOT    |Group=MB_HMI UnitId=203
g_stDummy                    AT %MW0 : ST_Dummy          |Read=0 Write=0 Auto=0 Group=MB_HMI UnitId=0
```

`Som2Modbus V2.3.2_Common\Som2Modbus.xml`:

```
G_stErrorList           AT %MW0 : ST_ErrorList                |Read=0 Write=0 Group=MB_HMI UnitId=100
G_stBackupRestoreCyclic AT %MW0 : ST_BackupRestoreCyclicComm  |Group=MB_HMI UnitId=101
G_stBackupRestoreError  AT %MW0 : ST_BackupRestoreError       |Read=0 Write=0 Group=MB_HMI UnitId=102
G_stManualReadWrite     AT %MW0 : ST_ManualReadWriteParameter |Read=0 Write=0 Group=MB_HMI UnitId=103
G_stExtendedCommand     AT %MW0 : ST_ExtendedComm             |Read=0 Write=0 Group=MB_HMI UnitId=104
```

Merk op — dit is de vorm die in de praktijk gebruikt wordt en die de ontleder aanvaardt:

- de opties staan **met spaties** gescheiden, niet met komma's;
- er staat **geen sluitende `|`**;
- er staat **geen `;`** op het einde van de regel.

Het optiepatroon dat je hier ziet, per bedoeling:

| Patroon | Betekenis in de praktijk |
|---|---|
| geen `Read`/`Write` | volle tweerichtingsstructuur, doorlopend gelezen én geschreven bij wijziging — `G_stMachine`, `G_stIOT_Comm` |
| `Write=0` | de PLC schrijft, de PC leest alleen — statusstructuren `G_stIO_Comm`, `G_stActualConfiguration_Comm` |
| `Read=0 Write=0` | de structuur bestaat wél in de C#-klasse, maar wordt niet gepolld: het PC-programma leest of schrijft ze zelf op het moment dat het nodig is — foutenlijst, backup/restore, handmatige parameter, extended command |
| `Read=0 Write=0 Auto=0` | volledig uitgeschakeld: `g_stDummy` staat er als plaatshouder en verdwijnt uit de gegenereerde klasse |

`Group=MB_HMI` doet bij een C#-conversie niets (scangroepen zijn een VJD/EOTE-begrip), maar
blijft ingevuld staan.

## Wat eruit komt

145 bestanden in `8_Communication`, waarvan `SOMM_PLC.cs` de hoofdklasse:

```csharp
public partial class PLC : class_ControllerCommunication
{
    public SOMM_ST_Machine                 G_stMachine                  { get; set; }
    public SOMM_ST_IO                      G_stIO_Comm                  { get; set; }
    public SOMM_ST_Configuration           G_stActualConfiguration_Comm { get; set; }
    public SOMM_ST_Machine_IOT             G_stIOT_Comm                 { get; set; }

    public PLC(class_ControllerCommunication Comm)
    {
        G_stMachine = new SOMM_ST_Machine();
        G_stMachine.BaseAddress = new ST_BaseAddress(){ ID = ++Comm.ID, Address = 0, UnitID = 254 };
        G_stMachine.SetComm(Comm);
        …
        Comm.AddVariableRange(G_stMachine.BaseAddress.ID, …, G_stMachine.Size, true,  true);
        Comm.AddVariableRange(G_stIO_Comm.BaseAddress.ID, …, G_stIO_Comm.Size, true, false);   // Write=0
        …
    }
}
```

`g_stDummy` komt er inderdaad **niet** in voor — dat is `Auto=0` in werking. En je ziet de
`Write=0` terug als de laatste `false` van `AddVariableRange`.

`SOMM_ST_Machine` zelf heeft `Size = 5220` woorden en verdeelt zijn ruimte in de
`BaseAddress`-setter: `stSettings.BaseAddress = value.Clone(2,0);`,
`stEditConfiguration.BaseAddress = value.Clone(1768,0);`, enzovoort.

## De PC-kant

**Binden gebeurt op het reinitialisatie-event**, niet één keer bij het opstarten —
`Program.cs`:

```csharp
public static PLC        Plc       = new PLC();          // parameterloos, voor offline
public static PLC_Common PlcCommon = new PLC_Common();
…
Pd3Control.OnCommunicationReinitialisation += OnPD3CommunicationInitialisation;

private static void OnPD3CommunicationInitialisation(class_ControllerCommunication comm)
{
    GeneralCommObject = comm;
    Plc       = new PLC(comm);
    PlcCommon = new PLC_Common(comm);
}
```

De oude aanpak (`new PLC(Pd3Control.ControllerCommunication, 254)`) staat er nog
uitgecommentarieerd; die gebruikte de derde constructor met één vaste unit-id en gaat niet
samen met het patroon "één unit-id per structuur".

**Lezen en schrijven is gewoon een property**, met het volledige pad van de PLC-structuur:

```csharp
Program.Plc.G_stActualConfiguration_Comm.stBase.stMachine.stClambPlier.etDropMode
Program.Plc.G_stMachine.stSettings.stTiltTable.astDropPosition[index].rXDropPosition
Program.Plc.G_stMachine.stSettings.stLoader.astPickPositions.Max[0]      // echte PLC-bovengrens
```

**Eigen logica hangt ernaast, niet erin.** De gegenereerde klassen worden bij elke conversie
overschreven, dus alles wat je zelf toevoegt zet je in een eigen map als extension methods of
als tweede deel van de `partial class`:

```
1_Classes\SOMM tools\SOMM_Functions.cs                         (helpers rond de structuren)
1_Classes\Tools\SOMM_ARRAY_OF_ST_LoaderPickPosition_extensions.cs
1_Classes\Tools\ET_ToolType_Extra.cs                           (uitbreiding op een gegenereerde enum)
```

**JSON serializable wordt echt gebruikt** — `Backup.cs` zet de PLC-data offline weg en terug:

```csharp
PLC jsonPLC = new PLC();                              // parameterloze constructor: geen verbinding
JsonConvert.PopulateObject(json, jsonPLC.G_stMachine);
```

Dat werkt omdat een structuur zonder `ControllerComm` op zijn interne velden terugvalt in
plaats van naar de lijn te schrijven.

## Werkvolgorde bij een wijziging aan een structuur

1. Structuur aanpassen in het ME-project. Komt er een nieuwe structuurinstantie bij, dan ook
   een `PRG_PD3ControlComm.AddDataPointer(<nieuwe unit-id>, …)` toevoegen.
2. Het ME-project opnieuw exporteren naar `…\03_Software\ME\ME2220_CU.export`.
3. De juiste Som2Modbus-installatie starten (`_CU` of `_Common`), eventueel de nieuwe regel
   in *Variables to Convert* zetten, en **Convert**.
4. **Nieuwe bestanden aan het C#-project toevoegen.** `Klant_CU_Profi.csproj` is een klassiek
   csproj: elk gegenereerd bestand staat er apart in als
   `<Compile Include="8_Communication\SOMM_….cs" />`. Een nieuwe structuur levert een nieuw
   bestand op dat niet vanzelf meegecompileerd wordt.
5. Herbouwen. Verdwijnt er een lid uit de PLC-structuur, dan breekt het PC-programma op de
   plaatsen waar het gebruikt werd — dat is de bedoeling, dat is de controle.

> ⚠️ Verwijderde of hernoemde bestanden blijven achter in `8_Communication`: *Empty directory
> first* staat hier uit. Een oud `SOMM_ST_X.cs` van een structuur die niet meer bestaat blijft
> dus meecompileren tot je hem zelf wist.
