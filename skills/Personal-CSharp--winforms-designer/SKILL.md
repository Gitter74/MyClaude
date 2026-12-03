---
name: Personal-CSharp--winforms-designer
description: Regels om WinForms-forms en UserControls in C# zo te schrijven dat ze in de Visual Studio designer openen en er zo representatief mogelijk uitzien - elke form/control krijgt een partial class met een .Designer.cs met InitializeComponent() (zonder loops, lokale variabelen of logica), afbeeldingen zitten als resource in de .resx op de control zelf (Button.Image, PictureBox.Image, ImageList) en worden niet at runtime geladen, runtime-logica staat buiten de designer. Bevat het vaste sjabloon van een .Designer.cs, wat de designer wel/niet aankan, en de valkuilen bij controls die in code worden opgebouwd.
when_to_use: Gebruik telkens je een WinForms-applicatie, Form, UserControl of dialoog in C# aanmaakt, wijzigt of nakijkt; wanneer iemand zegt dat een form "niet in de designer opent", "Het ontwerp kon niet geladen worden", of er in de designer leeg/anders uitziet dan at runtime; wanneer controls, knoppen of afbeeldingen via code (new Button, for-lus, Image.FromFile, Properties.Resources in de constructor) worden aangemaakt in plaats van in InitializeComponent; of wanneer je een .Designer.cs / .resx met de hand of via een script genereert.
---

# WinForms: alles ontwerpbaar in de Visual Studio designer

**Regel:** elke Form en elke UserControl in een WinForms-applicatie moet in de Visual Studio designer geopend en bewerkt kunnen worden, en de designer moet een zo getrouw mogelijk beeld geven van wat de gebruiker at runtime ziet. Wat de gebruiker visueel ziet, staat dus in `InitializeComponent()`, niet in handgeschreven code.

Reden: de designer leest `InitializeComponent()` om het scherm op te bouwen en **schrijft die methode volledig opnieuw** bij elke wijziging. Alles wat daar niet in het door de designer begrepen formaat staat, geeft ofwel een ontwerpfout ("Het ontwerp kon niet geladen worden"), ofwel verdwijnt bij de eerstvolgende designer-wijziging.

## 1. Bestandsopbouw per form / control

| Bestand | Inhoud |
|---|---|
| `FrmX.cs` | `public partial class FrmX : Form`, constructor, event-handlers, alle handgeschreven logica |
| `FrmX.Designer.cs` | `partial class FrmX`: veld `components`, `Dispose`, `InitializeComponent()`, en onderaan de velden van alle controls |
| `FrmX.resx` | resources van de form: afbeeldingen, iconen, ImageList-streams, lokaliseerbare eigenschappen |

- Elke form/control heeft **alle drie** (de `.resx` mag ontbreken zolang er geen resources zijn; zodra er een afbeelding of icoon in zit is hij verplicht).
- De constructor roept **`InitializeComponent()` als eerste** aan. Alles wat daarna komt is runtime-logica.
- De methode heet exact **`InitializeComponent`** (met z). Een andere naam wordt door de designer niet herkend.
- Nieuwe forms: voeg ze bij voorkeur toe via VS (*Add > Form*), of genereer exact dezelfde drie bestanden. Zet een handgeschreven form niet in één enkel `.cs`-bestand.
- Oude (niet-SDK) `.csproj`: koppel de bestanden met `<DependentUpon>` (`FrmX.Designer.cs` en `FrmX.resx` onder `FrmX.cs`, en `<SubType>Form</SubType>` of `UserControl` op het `.cs`-bestand). SDK-stijl projecten nesten automatisch op bestandsnaam.

## 2. Wat in `InitializeComponent()` mag en niet mag

**Mag (en moet):**
- `this.btnX = new System.Windows.Forms.Button();` voor elke control, daarna `SuspendLayout()` op form en containers.
- Per control een blok eigenschappen: `Name`, `Location`, `Size`, `Text`, `Font`, `Anchor`/`Dock`, `TabIndex`, `BackColor`, `Image`, `ImageAlign`, `TextImageRelation`, `UseVisualStyleBackColor`, enz.
- Hiërarchie via `this.pnl.Controls.Add(this.btnX);` / `Controls.AddRange(new Control[] {...})`.
- Event-koppelingen: `this.btnX.Click += new System.EventHandler(this.btnX_Click);`. De handler zelf staat in `FrmX.cs`.
- Kolommen en items via de designer-eigen `AddRange(new ... { ... })` met object-initialisatie (bv. `DataGridView.Columns`, `ListView.Columns`, `ToolStrip.Items`, `ComboBox.Items`).
- Aan het einde `ResumeLayout(false)` en waar de designer het zelf zet `PerformLayout()`.

**Mag niet:**
- **Geen lussen** (`for`, `foreach`, `while`): geen "maak 8 knoppen in een lus". Elke control staat uitgeschreven met eigen veld en eigen blok. Is er echt een herhaald patroon, maak er dan een eigen `UserControl` van (zelf ontworpen in de designer) en plaats meerdere exemplaren, elk uitgeschreven.
- **Geen lokale variabelen die je zelf declareert.** Elke control is een **veld** van de klasse (onderaan de `.Designer.cs`). De enige lokale variabele die voorkomt is `System.ComponentModel.ComponentResourceManager resources`, en die genereert de designer zelf zodra er resources zijn - niet zelf toevoegen of hernoemen.
- **Geen logica**: geen `if`, geen berekeningen, geen methodeaanroepen naar eigen code, geen toegang tot bestanden, database, instellingen, netwerk of hardware.
- **Niets wat at runtime iets laadt** voor het uiterlijk (zie volgende punt).

## 3. Afbeeldingen en knoppen met afbeeldingen

De afbeelding **zit in de control** (in de `.resx` van de form) en wordt via de designer gezet. Ze wordt niet at runtime geladen.

In `InitializeComponent()`:

```csharp
System.ComponentModel.ComponentResourceManager resources =
    new System.ComponentModel.ComponentResourceManager(typeof(FrmX));
// ...
this.btnSave.Image = ((System.Drawing.Image)(resources.GetObject("btnSave.Image")));
this.btnSave.ImageAlign = System.Drawing.ContentAlignment.MiddleLeft;
this.btnSave.TextImageRelation = System.Windows.Forms.TextImageRelation.ImageBeforeText;
```

- Resourcesleutel = `<controlnaam>.<eigenschap>` (`btnSave.Image`, `picLogo.Image`, `$this.Icon` voor het form-icoon, `imgList.ImageStream` voor een ImageList). Dit is wat de designer zelf schrijft; volg die naamgeving zodat de designer ze terugvindt.
- Een `Button`/`ToolStripButton`/`MenuItem` met icoon: zet `Image` (en `ImageAlign` + `TextImageRelation`) op de control zelf. Meerdere afbeeldingen die bij één control horen (TreeView, ListView, TabControl): `ImageList` als component in de designer, en op de control `ImageList` + `ImageIndex`/`ImageKey`.
- **Verboden voor het uiterlijk:** `Image.FromFile(...)`, `new Bitmap(path)`, `Image.FromStream(...)`, `Properties.Resources.X` in de constructor/`Load`-handler om een knop of PictureBox op te vullen. Dan is de designer leeg en de afbeelding van de knop onzichtbaar tijdens ontwerp.
- `Properties.Resources.X` rechtstreeks in `InitializeComponent()` is wat de designer schrijft als de afbeelding via *Project resource file* gekozen is; dat opent ook, maar de voorkeur gaat naar *Local resource* (afbeelding in de `.resx` van de form zelf), omdat ze dan echt "in de knop zit".
- Moet een afbeelding at runtime wél wisselen (bv. statuslampje groen/rood), zet in de designer de **standaardtoestand** al op de control, en wissel pas daarna in code (`btn.Image = ...`). Zo toont de designer een representatieve toestand.

Resx met de hand/script genereren: gebruik `System.Resources.ResXResourceWriter` (of `ResGen`) om een `Bitmap`/`Icon` onder de sleutel `<controlnaam>.Image` weg te schrijven. Controleer daarna door het form in VS te openen en bij de control de eigenschap *Image* te bekijken (staat er een voorbeeld, dan klopt de sleutel en het type). Het exacte `type=`-attribuut in de `.resx` hangt af van het doelframework (.NET Framework of .NET); schrijf het dus met de writer en typ het niet over.

## 4. Zo representatief mogelijk in de designer

- Geef elke control in de designer de **echte waarden**: de uiteindelijke `Text`, `Font`, `Size`, `Location`/`Dock`/`Anchor`, kleuren, `MinimumSize`, `ClientSize` van het form, `AutoScaleMode`/`AutoScaleDimensions`. Geen lege labels, tekstvakken of knoppen die pas at runtime hun tekst krijgen: zet een representatieve voorbeeldtekst in de designer en overschrijf hem in code.
- **Layout via containers** (`TableLayoutPanel`, `FlowLayoutPanel`, `SplitContainer`, `Panel` + `Dock`) die in de designer zichtbaar werken, in plaats van posities in code uit te rekenen.
- **Gevulde lijsten/tabellen**: definieer kolommen (`DataGridView.Columns`, `ListView.Columns`) en een paar voorbeeldrijen/-items in de designer als dat de weergave beter toont; `BindingSource` als component in de designer, gebonden via `DataSource` in de designer of kort na `InitializeComponent()`.
- **Menu's, toolbars, statusbalk, contextmenu's, timers, tooltips, NotifyIcon**: als component in de designer, niet in code gebouwd.
- **Zelfgemaakte controls** (`UserControl` of `Control` met `OnPaint`): moeten zonder argumenten construeerbaar zijn, mogen in hun constructor, `OnLoad` en `OnPaint` **niets doen dat faalt zonder runtime-omgeving** (geen verbinding, bestand, PLC, singleton). Beveilig runtime-only code met `if (LicenseManager.UsageMode == LicenseUsageMode.Designtime) return;` - in de constructor, `OnLoad` en `OnHandleCreated`. (`this.DesignMode` is **niet** betrouwbaar in een constructor en bij geneste controls.) Teken in design mode een zinvol voorbeeld in plaats van niets.
- **Eigenschappen van eigen controls** die de designer moet kunnen zetten: publiek property met `[Category]`, `[DefaultValue]`, `[Description]`; eigenschappen die enkel runtime gelden `[Browsable(false)]` en `[DesignerSerializationVisibility(DesignerSerializationVisibility.Hidden)]`, zodat de designer ze niet in `InitializeComponent()` wegschrijft.
- Bouw het project vóór je een form met eigen controls in de designer opent; de designer laadt de gecompileerde assembly.

## 5. Sjabloon `.Designer.cs`

```csharp
namespace MijnApp
{
    partial class FrmX
    {
        /// <summary>
        /// Required designer variable.
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// Clean up any resources being used.
        /// </summary>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows Form Designer generated code

        /// <summary>
        /// Required method for Designer support - do not modify
        /// the contents of this method with the code editor.
        /// </summary>
        private void InitializeComponent()
        {
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(FrmX));
            this.btnSave = new System.Windows.Forms.Button();
            this.SuspendLayout();
            //
            // btnSave
            //
            this.btnSave.Image = ((System.Drawing.Image)(resources.GetObject("btnSave.Image")));
            this.btnSave.ImageAlign = System.Drawing.ContentAlignment.MiddleLeft;
            this.btnSave.Location = new System.Drawing.Point(12, 12);
            this.btnSave.Name = "btnSave";
            this.btnSave.Size = new System.Drawing.Size(120, 32);
            this.btnSave.TabIndex = 0;
            this.btnSave.Text = "Opslaan";
            this.btnSave.TextImageRelation = System.Windows.Forms.TextImageRelation.ImageBeforeText;
            this.btnSave.UseVisualStyleBackColor = true;
            this.btnSave.Click += new System.EventHandler(this.btnSave_Click);
            //
            // FrmX
            //
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 13F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(484, 261);
            this.Controls.Add(this.btnSave);
            this.Name = "FrmX";
            this.Text = "FrmX";
            this.ResumeLayout(false);
        }

        #endregion

        private System.Windows.Forms.Button btnSave;
    }
}
```

`FrmX.cs`:

```csharp
public partial class FrmX : Form
{
    public FrmX()
    {
        InitializeComponent();
        // runtime-logica pas hier
    }

    private void btnSave_Click(object sender, EventArgs e) { /* ... */ }
}
```

Heeft het form geen resources, laat dan de `resources`-regel (en de `.resx`-verwijzingen) weg; de designer voegt ze zelf toe zodra nodig.

## 6. Valkuilen

| Situatie | Gevolg | Oplossing |
|---|---|---|
| Controls in een `for`-lus aangemaakt | Designer toont niets of gooit ze weg bij de volgende wijziging | Uitschrijven in de designer, of een eigen `UserControl` en meerdere uitgeschreven exemplaren |
| Afbeelding in constructor geladen | Designer: lege knop; extra bestand nodig at runtime | Image in de `.resx` via de designer |
| Eigen code in `InitializeComponent()` | Wordt bij de volgende designer-wijziging overschreven | Verplaats naar de constructor, na `InitializeComponent()` |
| Handgeschreven lokale variabele in `InitializeComponent()` | Designer kan de methode niet terug serialiseren | Veld of weglaten |
| Eigen control opent niet in designer | Constructor of `OnLoad` raakt runtime-resources | `LicenseManager.UsageMode`-controle, parameterloze constructor |
| Form gebouwd in één `.cs`-bestand zonder `.Designer.cs` | Geen designer-ondersteuning | Opsplitsen in partial class + `.Designer.cs` + `.resx` |
| Control hernoemd met de hand in de `.Designer.cs` maar niet in `.cs` en `.resx` | Build- of resource-fouten (`btnX.Image` niet gevonden) | Hernoemen via de designer (Properties > Name) of overal consistent |
| Dubbelklik in de designer maakt een lege handler | Normaal gedrag | Handler vullen in `FrmX.cs`, niet in de Designer-file |

## 7. Bij nakijken van een bestaande applicatie

Per form controleren: (1) bestaat er een `.Designer.cs` met `InitializeComponent()`? (2) bevat die methode lussen, zelfgedeclareerde lokale variabelen of eigen logica? (3) worden afbeeldingen of knop-iconen via `Image.FromFile`/`Properties.Resources` buiten de designer gezet? (4) staan teksten, groottes en kleuren in de designer of worden ze pas at runtime gezet? (5) opent het form effectief in VS zonder foutmelding?

## Geanalyseerd / status

- Dit is een algemene conventie voor WinForms-werk (Visual Studio designer, `ComponentResourceManager`, `.resx`); er is hiervoor **geen specifieke code uit een eigen project** doorgelezen. Het sjabloon in punt 5 volgt de standaardvorm die de designer zelf genereert; de exacte regels (bv. `AutoScaleDimensions`, `PerformLayout`) verschillen licht per VS- en .NET-versie.
- Niet bevestigd: het exacte `type=`-attribuut van resx-afbeeldingen per doelframework (.NET Framework versus .NET) - laat dat door `ResXResourceWriter` of VS schrijven.
- Opgesteld 2026-10-20.
