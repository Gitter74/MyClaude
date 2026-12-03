# Een C#-project klaarmaken voor AUT_TranslationHelper_C

Alles hieronder is nodig **vóór** je de eerste keer `Translate` drukt. Het
voorbeeld is `R:\Projects\<Klant>\CU_Master` (assembly `Klant_CU_Profi`).

## 1. Projecttype

De tool leest de te scannen bestanden uit de `.csproj`:

```csharp
// MainForm._analyseCsProj()
foreach (XmlNode node in doc.DocumentElement.ChildNodes)
    if (node.Name == "ItemGroup")
        foreach (XmlNode subnode in node.ChildNodes)
        {
            if (subnode.Name != "Compile") break;
            ...ProjectFiles.Add(ProjectDir + "\\" + attribute.InnerText);
        }
```

Gevolgen:

- **Enkel een klassiek (non-SDK) .NET-Framework-project werkt.** Een SDK-style
  csproj somt zijn bestanden niet op → lege boom → de tool vindt niets.
- Een `<ItemGroup>` wordt afgebroken zodra er een niet-`Compile`-item in staat.
  Staan je `.cs`-items door elkaar met `EmbeddedResource`/`None`, dan mis je
  bestanden. In de praktijk groepeert Visual Studio ze netjes.
- Alleen de **boom** komt uit de csproj. De rewrite bij `Translate` loopt
  daarna recursief over *alle* `.cs` onder de projectmap (zie SKILL.md).

## 2. De UIStrings-resources

Maak (bv.) `Resources\Languages\` met daarin:

| Bestand | Rol |
|---|---|
| `UIStrings.resx` | de basistaal (Engels). Wordt door de tool volledig overschreven. |
| `UIStrings.Designer.cs` | de gegenereerde klasse `UIStrings` met één property per tekst. **Bron van de namespace voor de tool.** |
| `UIStrings.zu.resx` | kopie van de basistekst; wordt elke ronde geregenereerd |
| `UIStrings.zu.Designer.cs` | **moet leeg blijven** (0 bytes) |

Csproj-fragmenten (exact zoals in CU_Master):

```xml
<ItemGroup>
  <Compile Include="Resources\Languages\UIStrings.Designer.cs">
    <AutoGen>True</AutoGen>
    <DesignTime>True</DesignTime>
    <DependentUpon>UIStrings.resx</DependentUpon>
  </Compile>
  <Compile Include="Resources\Languages\UIStrings.zu.Designer.cs">
    <AutoGen>True</AutoGen>
    <DesignTime>True</DesignTime>
    <DependentUpon>UIStrings.zu.resx</DependentUpon>
  </Compile>
</ItemGroup>
<ItemGroup>
  <EmbeddedResource Include="Resources\Languages\UIStrings.resx">
    <Generator>PublicResXFileCodeGenerator</Generator>
    <LastGenOutput>UIStrings.Designer.cs</LastGenOutput>
    <SubType>Designer</SubType>
  </EmbeddedResource>
  <EmbeddedResource Include="Resources\Languages\UIStrings.zu.resx">
    <Generator>PublicResXFileCodeGenerator</Generator>
    <LastGenOutput>UIStrings.zu.Designer.cs</LastGenOutput>
  </EmbeddedResource>
</ItemGroup>
```

### Hoe de tool namespace en doelmap vindt

```csharp
resxDesignerFile = ProjectFiles.First(f => name == "UISTRINGS.DESIGNER.CS");
Namespace           = <de tekst na "namespace " in dat bestand>;   // Klant_CU_Profi.Resources.Languages
UIStringNamespace   = $"{Namespace}.UIStrings";
Path_ProjectLanguage= <map van UIStrings.resx>;
```

⚠ **Bestaat `UIStrings.Designer.cs` niet als `<Compile Include>`, dan blijft
`Namespace` leeg** en schrijft de tool verwijzingen als `.UIStrings.Foo` in je
code, en heeft ze geen doelmap om de resx naartoe te kopiëren. Bootstrap dus
eerst met een handmatig aangemaakte (lege) resx + *Run Custom Tool* in Visual
Studio.

De gegenereerde klasse is `internal class UIStrings` (ResGen `/str:csharp` maakt
geen public klasse). Dat volstaat zolang alle code in dezelfde assembly zit.
Elke assembly die vertaalde teksten toont heeft dus **zijn eigen** UIStrings —
in CU_Master zie je daarom `Klant_CU_Profi.resources.dll`,
`Klant_Functions.resources.dll` en `KlantCNC2.resources.dll` naast elkaar
in elke taalmap.

### Waarom `zu` — dit is onze "default taal"-slot

`zu` (Zulu) is bewust gekozen als **cultuurcode die op geen enkele machine de
systeemtaal is**, en dient bij ons als expliciete *default*-taal.

Het probleem dat het oplost: laat je de taalkeuze op "default" staan, dan valt
.NET terug op `Thread.CurrentUICulture`, en dat is de **taal van de computer**.
Op een machine met een Duitse of Franse Windows-installatie kreeg je zo de teksten
van die taal terug in plaats van het Engels dat wij als default bedoelen. Door
`zu` te maken en dat als default-keuze te gebruiken, is er altijd een *expliciete*
cultuur actief die niets met de computertaal te maken heeft — en in die satellite
staan onze Engelse basisteksten.

Praktische gevolgen:

- **`zu` moet altijd gelijk lopen met de basisteksten.** Daarom regenereert de
  tool het slot bij élke `Translate` als exacte kopie van `UIStrings.txt`
  (`CreateUIstringsTXT("zu", false)` — geen prefix, geen testtekst).
- MSBuild bouwt er vanzelf `bin\<config>\zu\<exe>.resources.dll` van, dus je hebt
  altijd één volledige, geldige satellite-assembly.
- Zet er een `zu.png` bij, anders verschijnt de taal niet in de keuzelijst
  (`GetAvailableLanguages` vereist een afbeelding naast de DLL).
- De bijhorende `UIStrings.zu.Designer.cs` moet **leeg** blijven: een tweede
  gegenereerde klasse `UIStrings` in dezelfde namespace breekt de compilatie. De
  tool doet dat zelf:

```csharp
System.IO.File.WriteAllLines(ProjectLanguagepath + "\\UIStrings.zu.Designer.cs", new string[0]);
//The zu.Designer.cs file needs to be empty!! (TG 01/08/2025)
```

## 3. `TranslateComponent()` per control

Elke Form/UserControl met vertaalbare designerteksten krijgt:

```csharp
public void TranslateComponent()
{
}
```

of, als er een basisklasse is die er zelf ook een heeft:

```csharp
public override void TranslateComponent()
{
}
```

De **body laat je leeg** — de tool vult ze. Na een ronde ziet ze er zo uit
(voorbeeld `2_UserControls\IOT\UC_IOT.cs`):

```csharp
public override void TranslateComponent()
{
         this.txt_machinenumber.TextLabel = Klant_CU_Profi.Resources.Languages.UIStrings.Machine_number;
         this.myTitleLabel1.Text          = Klant_CU_Profi.Resources.Languages.UIStrings.Machine_info;
         this.uc_machinerunning.Title     = Klant_CU_Profi.Resources.Languages.UIStrings.Machine_running_time;
         base.TranslateComponent();      // enkel bij 'override', automatisch toegevoegd
}
```

Regels die de tool hanteert:

- Ze zoekt de methode op de tekst `void TranslateComponent(` in de `.cs`.
  **Ontbreekt die, dan slaat ze het bestand over** met een melding
  *"No 'TranslateComponent' method found in '…'"* (je kan die melding uitzetten
  voor de rest van de run).
- De bijhorende designer wordt gezocht als `<naam>.Designer.cs` naast de `.cs`.
  Een partial met de naam `<naam>_Translations.cs` mapt ook op
  `<naam>.Designer.cs` — handig om de gegenereerde code apart te houden.
  Bestaat er geen aparte designer, dan wordt de `.cs` zelf afgezocht op
  `InitializeComponent()`.
- Bestandsnamen met meer dan één punt (buiten de extensie) worden overgeslagen.
- Roep `TranslateComponent()` aan in de constructor, ná `InitializeComponent()`.

## 4. De control-boom vertalen bij een taalwissel

```csharp
// Klant_Common\1_Classes\Static\ProgramTools_Translation.cs
public static void TranslateAllControls(Control control)
{
    if (control is IF_TranslateComponent) (control as IF_TranslateComponent).TranslateComponent();
    foreach (Control c in control.Controls) TranslateAllControls(c);
}
```

Laat je controls `IF_TranslateComponent` implementeren (interface met alleen
`void TranslateComponent();`).

## 5. Taalkeuze bij runtime

De klasse `Languages` (voorbeeld:
`R:\Projects\<Klant>\Klant_Common\1_Classes\Settings\Languages.cs`):

```csharp
public void SetLanguage(string code)
{
    if (string.IsNullOrWhiteSpace(code)) code = "";
    ActualCode = code;
    if (string.IsNullOrEmpty(code)) code = DefaultCode;          // "EN"
    Thread.CurrentThread.CurrentUICulture = new CultureInfo(code, false);
}

public void GetAvailableLanguages()   // scant de mappen naast de exe
{
    var filename = Path.GetFileNameWithoutExtension(Application.ExecutablePath) + ".resources.dll";
    foreach (var dir in Directory.GetDirectories(Directory.GetCurrentDirectory()))
        if (Directory.GetFiles(dir, filename).Any())
            // mapnaam = taalcode; enkel opgenomen als er ook een .png/.jpg in staat
}
```

en de aanroep in de hoofdcyclus (`9_Main\BaseForm.cs`):

```csharp
if (!Program.Languages.IsActualCode(Program.ProgramData.Language))
{
    Program.Languages.SetLanguage(Program.ProgramData.Language);
    foreach (var f in forms) ProgramTools.TranslateAllControls(f);
}
```

Onthouden:

- Een taal verschijnt pas in de lijst als de map **zowel** de
  `<exe>.resources.dll` **als** een `.png`/`.jpg` (vlag) bevat.
- `Languages.DefaultCode` staat op `"EN"` en de klasse voegt een `EN`-item toe als
  er geen `en`-map is. Vertrouw daar niet blind op: valt de keuze terug op de
  neutrale resources, dan bepaalt `CurrentUICulture` — en dus de **taal van de
  computer** — wat je te zien krijgt. Gebruik daarom het `zu`-slot als expliciete
  default (zie hierboven).
- Teksten die via `string.Format(UIStrings.X, …)` lopen krijgen de vertaling
  automatisch mee; teksten die je zelf opsloeg in een variabele niet — vandaar
  dat `TranslateComponent()` bij élke taalwissel opnieuw draait.
