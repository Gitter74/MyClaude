---
name: Boschert-LaserMachine--winforms-plc-architectuur
description: Opbouw van de multi-form WinForms-applicatie BoschertCNC (C#, .NET 4.5.2) en haar PLC-communicatie - Program.cs (statische singletons), BaseForm als MDI-host met CycleTimer, MenuForm/MenuForm_Base, clsCyclicSubRoutines (CyclicSR, RegisterSR, TriggerTimer), Program.NewFormName/ShowForm, SOMM_*-structs met ReadType/WriteType (PlcLaser, PlcCombiLaser, PlcLoader, PlcCommon), PD3Control-verbinding, laden/bewaren van settings (ProgramSettings XML, ProgramData, CuttingSettings, Tools.json, StackInfo, LastFigureFile, Program.SaveSettings/SaveLast), popups (PopupForm), UC-instellingenschermen (IF_ParameterLayoutControl, ObjectSettings2 PutSettings/GetSettings), foutenafhandeling, opstartvolgorde en afsluiten.
when_to_use: Gebruik bij elke wijziging of vraag over de algemene structuur van BoschertCNC - een nieuw scherm/popup/UserControl toevoegen, "hoe wordt een form geupdatet", "waar komt TriggerTimer vandaan", "hoe lees/schrijf ik een PLC-variabele", "hoe wordt de communicatie up-to-date gehouden", "waar worden instellingen bewaard/geladen", "hoe wissel ik van scherm", "waarom blijft een popup niet updaten", "waarom wordt een setting niet bewaard", of als je een nieuwe multi-form WinForms-app met PLC-communicatie volgens hetzelfde patroon wil opzetten.
---

# BoschertCNC - multi-form WinForms + PLC-communicatie

Kernidee: **een enkele UI-thread-timer (`CycleTimer` in `BaseForm`, ~elke tik) doet alles.** Hij houdt de verbinding met de PLC in stand, volgt statussen op, voert globale commando's uit (`Program.NewFormName`, `Program.SaveSettings`, ...) en roept op het einde `Program.CyclicSR.Update()` aan, dat de `TriggerTimer()` van het **zichtbare** form (en geopende popups) uitvoert. De PLC-data zit niet in events maar in **struct-objecten die zichzelf live met de PLC spiegelen**; een form leest ze gewoon in `TriggerTimer` en schrijft ze door een veld te zetten.

Code staat in twee repo's: `BoschertCNC` (deze applicatie) en `BOSCHERT_Common` (`Boschert_Functions`-library: `MenuForm_Base`, `PopupForm`, `clsCyclicSubRoutines`, `FILES`, `IF_ParameterLayoutControl`, ...). Namespaces: `BoschertCNC` / `Boschert_Functions`. De library kent `Program` van de applicatie niet; ze praat via `Boschert_Functions.Program_Fc` (zie "Program_Fc-brug").

## 1. Opbouw in lagen

```
Program (static)  ──── singletons: Settings, Log, Errors, Pd3Control, PlcLaser/PlcCombiLaser/PlcLoader/PlcCommon, CyclicSR, ...
   │  Main() -> Application.Run(new BaseForm())
BaseForm (MDI-parent, 9_Main/BaseForm.cs)
   ├─ StartupTimer  : stapsgewijs opstarten (iStartUp 1..3)
   ├─ CycleTimer    : hart van de app (CycleTimer_Tick)
   ├─ forms[]       : lijst MenuForm_Base-schermen (MdiParent=BaseForm, Dock=Fill, telkens maar 1 zichtbaar)
   └─ popups        : Popup_Alarms, Frm_MessageBox, Frm_Processing, ... (PopupForm / Frm_*)
MenuForm_Base (Common) <- MenuForm (BoschertCNC) <- Frm_Mainform, Frm_RunForm, Frm_Joblist, Frm_Settings, ...
   (header/footer/menu/foutbalk zitten in MenuForm_Base)
UserControls (UC_*) : stukken van een form, met IF_ParameterLayoutControl voor instellingenpanelen
SOMM_*-structs (8_Communication) : PLC-spiegel, hangen aan class_ControllerCommunication (ControllerComm.dll / PD3Control.dll)
```

### Program.cs (statische "globale toestand")
Alle gedeelde objecten zijn `static` op `Program` (niet via DI). De belangrijkste:

| Veld | Doel |
|---|---|
| `Program.baseForm` | De MDI-host. `Program.Execute(Action)` delegeert hiernaar. |
| `Program.Settings` (`ProgramSettings`) | Programma-instellingen, XML (`Settings.xml`). |
| `Program.ProgramData` | UI-toestand (taal, ...), `ProgramSettingsFile`; mag gewist worden zonder dat het programma stuk gaat. |
| `Program.CuttingSettings`, `StudWeldingSettings`, `ToolSettings`, `ToolPost`, `PredefinedPlates`, `PasswordLevel`, `PersistentData`, `UIData`, `StackInfo` | Overige instellingen/data, elk met `Load()`/`Save()`. |
| `Program.Data` (`clsData`) / `Program.JobData` | Actuele plaat / joblist. |
| `Program.Log` (`Diagnostics`), `Program.Errors`, `Program.Warnings` (`ErrorClass`) | Logging (ook naar DiagViewer) en foutenlijsten. |
| `Program.Pd3Control` (`PD3Control`) | Verbinding + status + motoren van de controller; `Pd3Control.ControllerCommunication` is de `class_ControllerCommunication` waaraan alle SOMM-structs hangen. |
| `Program.PlcLaser`, `PlcCombiLaser`, `PlcLoader`, `PlcCommon` | De PLC-spiegels (zie 3). |
| `Program.CyclicSR` (`clsCyclicSubRoutines`) | Registratie van de per-tik update van forms/popups (zie 4). |
| `Program.NewFormName`, `ExitApplication`, `SaveLast`, `SaveSettings`, `SaveProgramData`, `BackupActualState_comment` | **Globale commando's**: je zet een veld, `CycleTimer_Tick` voert het uit en reset het (zie 6). |
| `Program.MachineType` (`ET_MachineType`, uit `Program.Settings.MachineType`) | Bepaalt welke varianten (Combi, Loader, MPL4020) actief zijn; `MachineType.IsCombi()`. |
| `Program.WorkOffline` | Zonder controller werken (offline config uit json). |

`Program.Main` doet: enkel-instantie-controle, `Settings.xml` laden (`LoadSaveObjects.Load(FILES.SettingsFile, Program.Settings)`), `Settings.Check()`, `Program.LinkBoschertFunctions()`, exception-handlers (enkel zonder debugger), `Application.Run(baseForm)`.

## 2. Opstart (BaseForm)

1. `BaseForm()`-constructor: maakt `Frm_Home` (eerste form, "StartingUp"), toont hem, maakt `Frm_Processing`, zet `iStartUp=1`, start `StartupTimer`.
2. `StartupTimer_Tick`: **`iStartUp==1`** -> `Init()` -> `Program.InitProgram()` (Pd3Control-setup, SOMM-logging, `OnPD3CommunicationInitialisation` = de PLC-structs aanmaken, programma-argumenten `\DEBUG`, `\REMOTE=ip`, `\SHOWLOG`, ...; start `Program.Automation` (MCP-bridge) en evt. `RemoteIOServer`). **`iStartUp==2`** -> `ProgramData` laden (`LoadSaveData<ProgramData>`, `FILES.ProgramSettingsFile`), taal zetten, `LoadSaveObjects.OnError` koppelen. **`iStartUp==3`** -> `PersistentData`, `PasswordLevel`, `ToolSettings` (alleen combi), `CuttingSettings`, `StudWeldingSettings`, `ProcessMotion.Init()`, `PredefinedPlates`, `StackInfo`, licentie; daarna `AddForm(new Frm_...())` voor alle schermen (Mainform, RunForm, Joblist, Settings, Maintenance, CuttingParameters, ToolParameters, ToolPost, Loader, Help, Statistics), `CycleTimer.Enabled=true`, positie herstellen, `frmHome.StartingUp=false` (pas dan verschijnen de menuknoppen).
3. `AddForm`: `MdiParent=this`, geen min/max/control box, `Dock=Fill`, direct `_hideForm`. **Alle schermen bestaan dus vanaf de start permanent** (ze worden niet telkens opnieuw aangemaakt); `Show`/`Hide` wisselt enkel zichtbaarheid én registreert/deregistreert de update-routine.
4. Afsluiten: `Program.ExitApplication = true` -> `CycleTimer_Tick` wacht tot er niet meer wordt opgeslagen (`timer_SaveSettings_busy`/`timer_SaveLast_busy`), sluit alle forms, `Application.Exit()`; na 4 s (`tExitApplication.Done`) geforceerd. `CloseApplication()` doet `Pd3Control.Dispose()`, `Log.Dispose()`, `Environment.Exit(0)`.

## 3. PLC-communicatie: SOMM-structs

**Principe:** voor elke PLC-structuur (GVL/STRUCT in CODESYS) bestaat een C#-klasse `SOMM_ST_*` (automatisch gegenereerd; **niet met de hand aanpassen**, regenereren bij PLC-wijziging). De root-klasse `SOMM.<Naam>.PLC` (`SOMM_PLC.cs`) maakt per globale variabele (bv. `G_stMachine`, `G_stCuttingParameters`, `G_stMachineIOT`, ...) een struct-instantie met een `ST_BaseAddress {ID, Address, UnitID}` en registreert er een geheugenbereik van in de `class_ControllerCommunication` (`AddVariableRange(ID, UnitID, Address, Size, ...)`).

Elk veld is een property die rechtstreeks op de communicatiebuffer werkt:

```csharp
public bool xStartingUp {
    get { return ControllerComm.GetValue_Bit(UnitID, Address, Offset + _xstartingup); }  // leest de laatst ontvangen buffer
    set { ...log bij wijziging...;  ControllerComm.SetValue_Bit(UnitID, Address, Offset + _xstartingup, value); } // markeert voor wegschrijven
}
```

Gevolgen:
- **Lezen** = gewoon `Program.PlcLaser.G_stMachine.stStatus.xIsBusy` uitlezen. Er is geen await/callback; je krijgt de waarde van de laatste leescyclus. Zonder `ControllerComm` (null) geeft de property zijn lokale reserve-waarde.
- **Schrijven** = veld toewijzen (`stCommand.xJoystickNotAllowed = true`). De communicatieklasse stuurt het door volgens het `WriteType` van de struct. Commando's zijn meestal een bit dat de PLC zelf terug op FALSE zet (handshake): zet het en volg de status in de volgende tikken; zet het niet zelf terug tenzij het patroon dat vraagt.
- **Per struct instelbaar:** `ReadType` en `WriteType` (`SOMM_ST_Machine.ReadType/WriteType`, doorgegeven aan `ControllerComm.set_ReadType(ID, ...)`).

| `ReadType` | Betekenis |
|---|---|
| `Continuous` | Voortdurend inlezen (default voor `G_stMachine`). |
| `ReadOnce` | Eenmaal inlezen (bv. `PlcCommon.G_stErrorList`, om de foutlijst niet permanent te laden). |
| `None` | Niet inlezen. |

| `WriteType` | Betekenis |
|---|---|
| `UpdateOnChange` | Wijzigingen worden doorgeschreven (default). |
| `WriteOnce` | Eenmalig schrijven. |
| `None` | Nooit schrijven (zo wordt een "view"-instantie read-only gehouden). |

**Welke structs er zijn** (`Program.OnPD3CommunicationInitialisation`, wordt opnieuw aangeroepen bij `Pd3Control.OnCommunicationReinitialisation`):

| Object | Klasse (namespace) | Inhoud / wanneer actief |
|---|---|---|
| `Program.PlcLaser` | `SOMM.Communication.PLC` | Hoofdstruct `G_stMachine` (`stSettings`, `stStatus`, `stCommand`, `stMessageBox`, laser/chiller/gas/hoogtesensor), `G_stCuttingParameters`, `G_stMachineIOT`, ... Altijd. |
| `Program.PlcCombiLaser` | `SOMM.CombiLaser.PLC` | Combi-specifiek (stempel, die, strippers, strokecounters). Alleen echt verbonden als `MachineType.IsCombi()`; anders een lege dummy op een nieuwe `class_ControllerCommunication()`. |
| `Program.PlcLoader` | `SOMM.PortalLoader.PLC` | PortalLoader. Start met `ReadType=None, WriteType=None`; wordt pas `Continuous/UpdateOnChange` gezet door `BaseForm.CheckLoaderCommunicaton()` als de PLC-optie `PlcLaser.G_stMachine.stSettings.stOptions.xPortalLoader` aanstaat (en opnieuw bij verbinden/optiewijziging, via `xUpdatePLCLoader`). |
| `Program.PlcCommon` | `PLC_Common` | `G_stErrorList` (PLC-foutgeschiedenis), `ReadOnce`. |
| `Program.ExternalVisu` | `SOMM.ExternalVisu.PLC` | Enkel in view-modus (`\SHOW-LOADER`): alles op `Continuous` lezen en `WriteType.None`. |

### Verbinding houden en bewaken (in `CycleTimer_Tick`)
- **IP/instelling:** wijkt `Program.Pd3Control.IPAddress` af van `Program.Settings.IPAddress` (of van `Program.RemoteIP` uit `\REMOTE=`), dan disconnect, nieuw adres, `SetCredentials(...)`.
- **Reconnect:** `tConnected.IN = !Pd3Control.Connected; if (tConnected.Done) Pd3Control.Connect();` (0,5 s vertraging, `TOn` = tijdsvertraagde schakelaar).
- **Offline:** `Program.WorkOffline` -> `Pd3Control.Offline.Load()` en de PLC-structs worden gevuld met `JsonConvert.PopulateObject` uit `MachineSettings*.Offline.json` (`FILES.OfflineMachineSettingsFile`, `...Combi`, `...Loader`).
- **Virtueel:** `Pd3Control.VirtualMode = Program.Settings.Debug.TestMode`.
- **Bij eerste verbinding (`xWasConnected` false->true):** versie naar PLC (`Pd3Control.InterfaceS[2] = Application.ProductVersion`), taalbestanden en programma-backup van de controller (`ControllerTools`), `ToolPost.ReadFromPLC()`. De taal gaat via `Pd3Control.InterfaceS[1]`.
- **Gezondheidscontrole `BaseForm.CheckCommunication()`** (1x per 10 s zodra verbonden en `Pd3Control.Initialised`): elke struct heeft `uiStartCheck == 12345` en `uiEndCheck == 54321` (sentinels om een niet-passende C#<->PLC-structuur te detecteren; anders fout `Illegal_communication_structure_with_PLC__do_PC_an`); PLC-projectversie (Major.Minor uit projectnaam `..._Vx.y...`) moet gelijk zijn aan `Application.ProductVersion`; per Combi/Loader `ControllerCommunication.get_Diagnostics(id).Health`; `Diagnostics.ErrorCounter` en `Update`-tijd (>1500 ms) -> fouten `Communication_errors_active_`/`Long_communication_times_`.
- **Instellingen geldig:** `ActualStatus.xSettingsValid = (PlcLaser.G_stMachine.stSettings.dwCheckWord == 123456) && Pd3Control.Connected`. Schermen die van PLC-instellingen afhangen wachten hierop (bv. `Frm_Settings` doet `InitMenu()` zodra dit true wordt).
- **PLC herstart:** `PlcLaser.G_stMachine.uiRestarts` verandert -> schermen initialiseren opnieuw (`Frm_Settings.ReInitialise()`).

### Opgepast
- Alle structs en `Pd3Control`-getters worden op de UI-thread geraadpleegd in `TriggerTimer`; het inlezen zelf gebeurt in de communicatieklasse (eigen thread). Doe geen blokkerende PLC-handelingen in een tik.
- Een lokale kopie van een struct is een momentopname; de waarde in een veld van `Program.PlcLaser...` is de live waarde. Vergelijk je met een eerder bewaarde waarde (`prevX`), bewaar die dan zelf.
- Struct-klassen worden gegenereerd: een nieuw PLC-veld vraagt regeneratie van de `SOMM_*`-bestanden (NIET met de hand toevoegen), en daarna Build + test op `uiStartCheck/uiEndCheck`.

## 4. Forms bijwerken: TriggerTimer

**`clsCyclicSubRoutines` (`Program.CyclicSR`, Common/1_Classes/FormsStructure)** is een lijst van `(Guid id, naam, delegate, state)`.
- `RegisterSR(IF_FormWithId form, delegateCyclicSubroutine sr)`: voegt toe of zet bestaande op `state=1` (actief) met die delegate.
- `UnregisterSR(Guid id)` / `UnregisterSR(delegate)`: zet `state=2`; de eerstvolgende `Update()` verwijdert hem en bewaart zijn tijdsstatistiek.
- `Update()`: loopt achterwaarts door de lijst, roept van elk actief item de delegate aan (en meet duurtijd/periode: `GetUpdateData()`, te zien in het debugvenster) en verwijdert items met `state==2`.
- `BaseForm.CycleTimer_Tick` roept `Program.CyclicSR.Update()` aan (net voor het debugvenster, na alle globale taken).

**Form-keten:** `MenuForm_Base.Show()` -> `Initform()`, `RegisterSR(this, ExecuteTriggerTimer)`, `base.Show()`; `Hide()` -> `UnregisterSR`. `BoschertCNC.MenuForm` overschrijft `Show/ShowDialog/Hide` en registreert zelf (`base.Show(false)` om dubbel registreren te vermijden). `MenuForm.ExecuteTriggerTimer()` (new) doet app-specifiek werk (joblist-/joystickknoppen, teach-mode-beeld) en roept `base.ExecuteTriggerTimer()` aan, die: titel (virtual mode), knipper-timer, verbindingsstatus in de footer, referentieknop, loaderknop, gebruikersniveau, `UpdateStatus()`/`ShowStatusError()` (footer: foutbalk rood/oranje, tekst uit `Program.Errors`, `Pd3Control`-fouten, `Warnings`), en **tot slot `this.TriggerTimer()`** uitvoert.

**Jij schrijft per scherm enkel `public override void TriggerTimer()`:**

```csharp
public override void TriggerTimer()
{
    if (_timerBusy) return; _timerBusy = true;           // re-entrancy-bescherming als je Application.DoEvents of popups gebruikt
    base.TriggerTimer();                                  // ev. eerst
    lbl_Status.Text = Program.PlcLaser.G_stMachine.stStatus.xIsBusy ? "Busy" : "Ready";   // PLC -> UI
    cmd_Start.Enabled = Program.Pd3Control.Connected && !Program.Pd3Control.Status.CycleBusy;
    ...
    _timerBusy = false;
}
```

Regels:
- **Alleen het zichtbare scherm krijgt tikken** (Hide = unregister). Houd dus nooit logica die ook op verborgen schermen moet lopen in een `TriggerTimer`; zet die in `BaseForm.CycleTimer_Tick`.
- **Detecteer veranderingen** met `prev...`-velden (`if (x != prevX) { ... prevX = x; }`) om tekst/afbeeldingen niet elke tik te hertekenen (zie `MenuForm.lastTeachMode`, `prevStatusText`). Dit is performance-kritisch (touchscreen, MDI).
- **Knipperen / vertragen:** `TOn` (tijdsvertraging): `t.IN = cond; if (t.Done) { ...; t.Start(); }`. Geen `Thread.Sleep` of eigen `Timer` per scherm.
- **Gebeurtenissen van de PLC** (handshake-bits, `xUpdateVisu`, `xUpdateErrorList`): lees het bit, voer de actie uit, schrijf het bit terug naar false (zoals `Frm_RunForm.TriggerTimer` met `xUpdateVisu`).
- **UserControls in een form** met `IF_ParameterLayoutControl` hebben `UpdateControl()` dat het form zelf per tik aanroept (`foreach (IF_ParameterLayoutControl c in this.Controls.OfType<IF_ParameterLayoutControl>()) c.UpdateControl();` in `Frm_Settings.TriggerTimer`). Andere UserControls krijgen geen eigen registratie: het form roept ze aan.
- **Popups** (bv. `Popup_Continue`, `Popup_Clamps`) registreren zichzelf: `Program.CyclicSR.RegisterSR(this, TriggerTimer)` in `Show()`, `UnregisterSR(this.Id)` in `Close()`. Vergeet je dat, dan blijft de popup stil staan. Een popup die door een ander scherm verborgen wordt zonder `Close/Hide` blijft getikt worden: sluit hem altijd via zijn eigen `Close()`.
- **Kost:** de volledige tik (`CycleTimer_Tick` + `CyclicSR.Update`) wordt gemeten in `Program.ProgramDiag.CycleTimer` / `CycleTimerCycle`. Een traag `TriggerTimer` vertraagt dus de hele UI en de communicatiebewaking.

## 5. Van scherm wisselen

- Programmatic: `Program.NewFormName = "Frm_RunForm";` -> in de volgende `CycleTimer_Tick` roept `ShowForm(Program.NewFormName)` het wissel uit en wist de variabele. (Veilig vanuit elke context, ook vanuit popups/threads.)
- Intern: `BaseForm.ShowForm(string)` zoekt in `forms` op naam (hoofdletterongevoelig), `ShowForm(int)` -> `_showForm`: `_hideForm(ActualForm)`, `ActualForm = Index`, reflectie zoekt de `Show()` die in dat type zelf gedefinieerd is (via `DeclaringType.Name == formTypeName`) en roept die aan. **Gevolg:** een form moet zijn `Show()` zelf definiëren (override/new) als hij iets bij tonen moet doen; `Hide()` idem.
- `Frm_Home` wordt automatisch getoond (`Program.NewFormName = "Frm_Home"`) als het gebruikersniveau terugvalt op `low_level` (timeout van `PasswordLevel`; de timer wordt gereset zolang `Pd3Control.Status.CycleBusy` of de gebruiker iets doet, via `IdleTimeFinder`).
- Menuknoppen in `MenuForm_Base` roepen `OnCheckButtonClicked` aan (`MenuForm.OnCheckMenuButtonClicked`) waar je kan weigeren (`e.cancel`), bv. omdat een cyclus loopt.
- Lange handelingen met "bezig"-scherm: `Program.Execute(() => { ... })` (BaseForm toont `Frm_Processing`, voert de actie in een volgende tik uit op de UI-thread, verbergt hem weer; slechts 1 tegelijk, geeft false als er al eentje loopt).
- Het actieve scherm is opvraagbaar via `BaseForm.ActiveMenuForm` / actieve naam (gebruikt door de MCP-bridge).

## 6. Instellingen en data: laden en bewaren

**Twee soorten data:**

A. **PC-instellingen/-data** (bestanden in `<exe>\Settings`, `\Data`, `\Temp`; paden in `Boschert_Functions.FILES`):

| Object | Bestand (`FILES.*`) | Formaat/klasse | Laden | Bewaren |
|---|---|---|---|---|
| `Program.Settings` | `SettingsFile` = `Settings\Settings.xml` | XML, `LoadSaveObjects.Load/Save` | `Program.Main` (vóór de UI), daarna `Settings.Check()` (nullcontrole sub-objecten, defaults) | `Program.SaveSettings = n` -> `BaseForm.SaveSettings()` in een thread; logt een diff tegenover `LastSettings` (`ObjectSettings2.Compare_Objects`) |
| `Program.ProgramData` | `ProgramSettingsFile` | `LoadSaveData<ProgramData>` | `StartupTimer` (iStartUp 2) | `Program.SaveProgramData = true` (in de tik, niet in een thread) |
| `CuttingSettings` | `Settings\Cutting.xml` (`FILES.CuttingParameters`) | eigen `Load()/Save()` | iStartUp 3 | `Program.CuttingSettings.Save()` |
| `StudWeldingSettings` | `StudWelding.xml` | idem | iStartUp 3 | `Save()` |
| `ToolSettings` | `Tools.json` + `ToolsData.xml` | `Load()`, `LoadData()`, `LoadDefaultParameters()` | iStartUp 3 (alleen combi) | `Save()`, stroke counters via `IncrementTool` |
| `PasswordLevel`, `PredefinedPlates`, `PersistentData`, `UIData` | `Password.xml`, `Plates.xml`, persistente data, UI-posities | `Load()/Save()` | iStartUp 3 | `Save()`; `UIData` bewaart vensterpositie/scherm (`BaseForm_FormClosing`, `RestoreBaseFormPosition`) |
| `Program.StackInfo` | `StackInfo.json` | JSON | iStartUp 3 | `Save()` na elke `Analyse` en wijziging |
| Laatste plaat / joblist | `FILES.LastFigureFile` (zonder joblist) of `FILES.LastJobListFile` (met joblist) | `LoadSaveDataJSON<clsData>` / `JobData.Save` | `Frm_Mainform.timer_LoadLast_Tick` | `Program.SaveLast = n` -> `BaseForm.SaveLast()` in een thread (5 pogingen, `Thread.Sleep(50)`); zonder joblist wordt `Program.Data` bewaard, met joblist `JobData` (en een bestaand LastFigureFile verwijderd) |
| Backup van alles | `FILES.BackupDirectory` | `Backup.BackupActualState` | bij crash (`HandleProgramException`) of `Program.BackupActualState_comment = "..."` | ouder dan 30 dagen opgeruimd (`ProgramTools.CleanFiles`) |

Patronen:
- **Globale bewaar-commando's** (`SaveSettings`, `SaveLast`, `SaveProgramData`, `BackupActualState_comment`) zijn getallen/strings op `Program`; **de aanvrager zet ze, `CycleTimer_Tick` voert ze uit**. Het getal van `SaveLast`/`SaveSettings` dient enkel om te loggen wie het vroeg (zie `Frm_Joblist`: `SaveLast = 12`). Bewaren in een thread met `busy`-vlag; afsluiten wacht erop.
- **Fouten bij laden/bewaren** komen toe als event: `LoadSaveObjects.OnError += OnLoadSaveObjects` (BaseForm toont een `Frm_MessageBox` "Possible loss of data" met `Continue`). `LoadSaveObjects.Comment` bevat de context; de tekst bepaalt of "LOAD" of "SAVE" in de melding komt.
- **Compatibiliteit:** `Settings.Check()` en de `Check()` van elk datamodel vullen ontbrekende (nieuwe) sub-objecten met defaults zodat oude bestanden blijven laden. Volg dit patroon voor nieuwe velden: property + defaults in `Check()`, niet enkel in de constructor.
- Serialisatie: XML (`LoadSaveObjects`) of Newtonsoft JSON; `[JsonIgnore]`/`[XmlInclude]` sturen wat meegaat. Opgepast: een property met `private set` wordt door JSON **niet** teruggezet (bv. `clsData.Id` krijgt na elk laden een nieuwe `Guid`).

B. **Machine-instellingen** (in de PLC, niet op de PC): `Program.PlcLaser.G_stMachine.stSettings` (en `PlcCombiLaser...stSettings`, `PlcLoader...stSettings`). De PLC bewaart ze zelf (checkword 123456 = geldig, zie [[Boschert-LaserMachine--plc-settings]]). De PC is enkel een editor:
- Schermen met `IF_ParameterLayoutControl` (Init / OnActivate / UpdateControl / OnDeactivate / `OnFeedback`) gebruiken `ObjectSettings2`: `PutSettings(this.Controls, struct)` bij `OnActivate` (struct -> controls, op naam van het control) en `GetSettings(this.Controls, struct)` bij accepteren/`OnDeactivate` (controls -> struct, waarmee de velden in de PLC-struct geschreven worden en dus automatisch doorgestuurd via `WriteType=UpdateOnChange`). Voorbeeld: `UC_MachineSettings_Loader` (`PutSettings(..., Program.PlcLoader.G_stMachine.stSettings)`).
- Daarnaast hangen er live meetwaarden/teach-status aan `stTeachMode` (bv. `xMeasure`, `lrMeasuredValue`), die `UpdateControl()` per tik in labels zet.
- Offline werken = dezelfde structs vullen uit `MachineSettings*.Offline.json`.

## 7. Foutafhandeling, logging, meldingen

- **Eigen fouten:** `Program.Errors.AddError(priority, ET_Error.X, args...)` geeft een id terug; `RemoveError(id)` verwijdert; `Program.Warnings` idem voor waarschuwingen. `ET_Error` (BoschertCNC) en `ET_Error_FC` (Common); de tekst komt uit `UIStrings.resx` via de enumnaam (`ErrorClass.GetErrorText(...)`). Een fout in een tik die je zelf weer wilt weghalen (communicatiefout) bewaar je als id in een veld (`iCommunicatonErrorID`) en haal je weg wanneer de voorwaarde verdwijnt.
- **Weergave:** `MenuForm_Base.ShowStatusError()` kiest in vaste volgorde: geen verbinding (rood) -> PC-fouten prioriteit 1 -> PLC/as/control-fouten (`Pd3Control.Error(ET_ErrorType...)`, oranje-rood) -> overige PC-fouten -> waarschuwingen (donkeroranje) -> normaal. De status van PLC-fouten komt uit `Pd3Control.GetErrorText`.
- **Motorfouten** zijn events: `Pd3Control.Motor[i].OnMotorError += OnMotorError` (eenmaal gekoppeld zodra `Pd3Control.Initialised`).
- **PLC-berichtvensters:** `BaseForm.CheckMessageBox()` leest `PlcLaser.G_stMachine.stMessageBox` (`etType`) en toont/volgt een `Frm_MessageBox`, zet het antwoord terug in de struct. `CheckLoaderMessageBox` voor de loader (`Popup_MessageBoxLoader`, met `PlcLoader...stCommand.stMessageBox`). De HW start/stop-knoppen worden via `Program.PlcButtons.Update(xStartButton, xStopButton)` doorgegeven aan het actieve scherm (zodat bv. een popup met de fysieke knop kan gesloten worden; `RegisterOnPLCButton`).
- **Logging:** `Program.Log.Add("...")` schrijft naar bestand en DiagViewer (bron `m4020`, zie [[Team-Diagviewer--queries]]). SOMM-structs loggen veldwijzigingen via `SOMM.*.Logging.IfLogging` (`SommLogAdapter`). `Boschert_Functions.Logging.AddToLog(...)` voor de Common-library. Vergeet `//NOTRANS` niet bij vaste teksten die niet vertaald mogen worden.
- **Onbehandelde uitzondering** (enkel zonder debugger): `HandleProgramException` maakt een backup, logt, toont een `Frm_MessageBox` en sluit de applicatie.

## 8. Popups en dialogen

- `PopupForm` (Common): `PopupForm(Control owner)` zoekt het hoogste parent-form, centreert/`BringToFront` over de eigenaar (volgt zijn verplaatsing). `Show()` kan overschreven worden om `RegisterSR` toe te voegen (zie 4).
- Berichten: `new Frm_MessageBox(this).Show(text, Frm_MessageBox.MsgConfig.Ok, title, callback)`; resultaat via callback `(Frm_MessageBox.MsgResult result, object[] data)`.
- Wachtbalken: `Frm_Processing` via `Program.Execute`.
- Wil je een popup die automatisch sluit of zichzelf bevestigt (automatische joblist), dan doet hij dat in zijn eigen `TriggerTimer` (zie [[Boschert-LaserMachine--joblist-automatisch-doorlopen]]).

## 9. Taal en vertaling

`Program.Languages` + `UIStrings.resx` (+ taalbestanden). `BaseForm.CycleTimer_Tick` controleert `Program.ProgramData.Language`; wijkt die af van de actieve taal, dan `Languages.SetLanguage(...)` en `ProgramTools.TranslateAllControls(form)` voor **alle** forms; de taal gaat ook naar de PLC (`Pd3Control.InterfaceS[1]`). Strings die niet vertaald mogen: `//NOTRANS` (zie ook `//NOTRANSMARK=//NOTRANS` bovenaan sommige bestanden). Forms laten hun controls vertalen via `TranslateComponent()` (virtuele methode van `IF_TranslateComponent`).

## 10. Program_Fc-brug (Common <-> applicatie)

`Boschert_Functions.Program_Fc` is een statische brug: elke tik doet `Program.LinkBoschertFunctions()` (eerste actie van `CycleTimer_Tick`): kopieert PLC-status naar `ActualStatus` (`xStartingUp`, `xEmergencyStopOk`, `xSercosOk`, `xHomingBusy`, `xIsBusy`, `xSettingsValid`, `License`), vlaggen (`EnableDebugMode`, `WorkOffline`, `MachineType`), opties (`Options.Loader`, `ActiveDie`, `StudWelding` uit de PLC-opties) en verbindt referenties (`Settings`, `Errors`, `Warnings`, `Log`, `Pd3Control`, `PlcCommon`, `CyclicSR`, `ProgramData`, ...). Daardoor kan `MenuForm_Base` in de Common-library `Program_Fc.Pd3Control`, `Program_Fc.ActualStatus`, `Program_Fc.CyclicSR` gebruiken zonder `Program` te kennen. Commando's van de library naar de app: `Program_Fc.OnCommandRequest` (`ET_CMD.ChangePage`, `SaveProgramData`, `BackupRequest`, `UpdateControllerPogram`, `IOTextChanged`, ...) -> `Program.OnBoschertCommonCommand`. Wil je in de Common-library iets laten gebeuren in de app: voeg een `ET_CMD` toe en behandel hem daar.

## 11. Stappenplan: nieuw scherm / popup toevoegen

**Nieuw hoofdscherm (`Frm_X`):**
1. `Frm_X : MenuForm` (partial, met `.Designer.cs`; zie [[Personal-CSharp--winforms-designer]] voor de designerregels). Menuknoppen/menu-structuur erven van `MenuForm_Base`.
2. Constructor: `InitializeComponent()`, `TranslateComponent()`.
3. `public new void Show()`/`Hide()` enkel overschrijven als je iets bij tonen/verbergen wilt doen; roep `base.Show()` aan (die registreert de tik).
4. `public override void TriggerTimer()` met je PLC->UI-updates (met `prev`-vergelijkingen).
5. Registreren: in `BaseForm.StartupTimer_Tick` (iStartUp 3) `AddForm(new Frm_X());`. Naam = klassenaam (`ShowForm("Frm_X")`, `Program.NewFormName = "Frm_X"`). Kennen de menuknoppen hem? Voeg de verwijzing toe in `MenuForm`/de menu-structuur.
6. Nieuwe `.cs`-bestanden horen in `BoschertCNC - WithLib.csproj` (niet in het verouderde `BoschertCNC.csproj`), zie [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]].

**Nieuwe popup:** `Popup_X : PopupForm`; in `Show()` `Program.CyclicSR.RegisterSR(this, TriggerTimer)`; in `Close()` `UnregisterSR(this.Id)`; teksten via `UIStrings`.

**Nieuw PLC-veld gebruiken:** PLC-kant: veld toevoegen in de STRUCT; `SOMM_*` regenereren; C#: veld lezen/schrijven in `TriggerTimer`/handlers; en test `CheckCommunication` (start/end-sentinels).

**Nieuwe instelling (PC):** property op `ProgramSettings` (of subklasse), default in `Check()`, UI-control + `Program.SaveSettings = n` na wijziging. **Nieuwe instelling (PLC):** veld in `stSettings` (PLC), control met dezelfde naam, `PutSettings`/`GetSettings`.

## 12. Valkuilen

- Een tik die uitzondert, stopt de keten (`CyclicTimerBusy` blijft true, dus de hele UI bevriest). Probeer-vang foutgevoelige code en reset vlaggen als `_timerBusy`.
- Geen blokkerende wachttijden in `TriggerTimer` of een click-handler; gebruik de stappen-/`TOn`-aanpak of `Program.Execute`.
- Een verborgen form krijgt geen tikken meer; een popup die je niet sluit blijft doortikken en wint stilletjes tijd van de UI.
- `Program.NewFormName` wordt in de tik uitgelezen; zet je hem tijdens een scherm-wissel, dan kan hij pas in de volgende tik worden uitgevoerd.
- Gegenereerde `SOMM_*`-bestanden: wijzigingen gaan verloren bij regeneratie; pas de generator of PLC-struct aan, niet de C#-klasse.
- `Program.SaveLast`/`SaveSettings` bewaren in een thread: schrijf in die thread niet naar UI-controls.
- `clsData.Id` (private setter) en andere niet-geserialiseerde velden gaan bij laden verloren (nieuwe `Guid`); bouw geen vergelijkingen op die over een herlaad heen moeten gelden.
- De CODESYS-kant (PLC-programma) staat buiten de C#-repo; PLC-wijzigingen via de CODESYS MCP (zie `Team-Codesys--mcp`).

## Waar zoeken bij een concrete vraag

| Vraag | Plaats |
|---|---|
| Waarom updatet mijn form niet? | `MenuForm_Base.Show/Hide` en `clsCyclicSubRoutines.RegisterSR`; staat er een `override TriggerTimer`? Is het form zichtbaar? |
| Hoe/wanneer wordt een PLC-struct gelezen/geschreven? | `SOMM_ST_*.ReadType/WriteType`, `BaseForm.CheckLoaderCommunicaton`, `Program.OnPD3CommunicationInitialisation`. |
| Waarom is de loader-communicatie uit? | `PlcLoader` start op `None`; `CheckLoaderCommunicaton` zet hem aan als `PlcLaser...stOptions.xPortalLoader`. |
| Waar komt de foutmelding in de footer vandaan? | `MenuForm_Base.ShowStatusError`, `Program.Errors`, `Pd3Control.GetErrorText`. |
| Waar wordt X bewaard? | tabel in 6; paden in `Boschert_Functions.FILES` (`BOSCHERT_Common/0_ProgramSettings/Files.cs`). |
| Opstartvolgorde? | `BaseForm.StartupTimer_Tick` (iStartUp 1,2,3). |
| Schermwissel / toegangsniveau? | `Program.NewFormName`, `BaseForm.ShowForm`, `PasswordLevel`. |
| Hoe test ik een scherm zonder machine? | [[Boschert-LaserMachine--simulatie-testen-via-mcp]] (PcApp-MCP; `TestHook_LaserMachine`, `Program.Automation`). |

## Bronnen en geanalyseerd

Gelezen (BoschertCNC, branch `develop`, versie 2.28.0.2, 2026-11-10):
- `Program.cs` (alle singletons, `Main`, `InitProgram`, `OnPD3CommunicationInitialisation`, `LinkBoschertFunctions`, `OnBoschertCommonCommand`, `HandleProgramException`, `CloseApplication`).
- `9_Main/BaseForm.cs`: constructor, `StartupTimer_Tick`, `AddForm`, `ShowForm`/`_showForm`/`_hideForm`, `Execute`/`DoExecute`, `CycleTimer_Tick`, `CheckLoaderCommunicaton`, `CheckMessageBox`, `SaveLast`, `SaveSettings`, `CheckCommunication`.
- `1_Classes/FormsStructure/MenuForm.cs` (BoschertCNC): `Show/Hide`, `ExecuteTriggerTimer`, `PrepareRun`, `CreateVirtualJob`, `JoblistActive`.
- `BOSCHERT_Common/1_Classes/FormsStructure/clsCyclicSubRoutines.cs`, `MenuForm.cs` (`MenuForm_Base`: `Show/Hide`, `ExecuteTriggerTimer`, `UpdateStatus`, `ShowStatusError`), `PopupForm.cs` (alleen kop), `0_ProgramSettings/Files.cs` (paden), `2_UserControls/IF_ParameterLayoutControl.cs`.
- `8_Communication/LaserMachine/SOMM_PLC.cs`, `SOMM_ST_Machine.cs` (ReadType/WriteType, `SetComm`, voorbeeld-property `xStartingUp`).
- `9_Main/Frm_Settings.cs` (`TriggerTimer`), `9_Main/Frm_RunForm.cs` (`TriggerTimer`, begin), `9_Main/Popup/Cycle/Popup_Continue.cs` (`Show/Close`), `2_UserControls/Settings/UC_MachineSettings_Loader.cs` (`PutSettings/GetSettings`).

Niet zelf doorgelezen (alleen op naam bekend): de broncode van `class_ControllerCommunication`/`PD3Control` (binaire DLL), `LoadSaveObjects`/`LoadSaveData`/`ObjectSettings2` (CommonToolsLibrary.dll), `Diagnostics`, `PasswordLevel`, `UIData`, het interne gedrag van `ReadOnce`/`WriteOnce` en de precieze communicatiecyclus. Het opstartgedrag van de menu-structuur (hoe knoppen aan schermen gekoppeld worden) staat niet uitgeschreven. Wijzigen `BaseForm.CycleTimer_Tick`, `Program.OnPD3CommunicationInitialisation` of `MenuForm_Base.Show/Hide`, dan moet deze skill opnieuw bekeken worden.
