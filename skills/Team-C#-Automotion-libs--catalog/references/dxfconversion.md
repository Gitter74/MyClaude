# DXFConversion

Alles wat met tekeningen te maken heeft: het geometriemodel, DXF lezen en schrijven, en
het tekenvenster waarin de operator een stuk ziet.

**Namespaces:** `DXFConversion`, `.Entities`, `.Entities.Classes`,
`.Entities.Extensions`, `.Entities.Interfaces`, `.UserControls`, `.Popups`, plus de
losse `DXFLib`.

Twee lagen die je uit elkaar moet houden:

| Laag | |
|---|---|
| **`DXFLib`** | het ruwe DXF-bestandsformaat: `DXFDocument`, `DXFEntity` en per entiteittype een klasse (`DXFArc`, `DXFCircle`, `DXFLWPolyLine`, `DXFInsert`, `DXFHatch`, `DXFText`, …), `DXFHeader`, `DXFBlock`, tabellen |
| **`DXFConversion.Entities`** | óns model: `Figure` met `Entities`, `Point`, `Arc`, `Area`, plus extensies (`Translate`, `Rotate`, `Update`, `AddRectangle`, …) |

`StandardFigureInformation` uit deze library is de basisklasse van de
`FigureInformation` die machineprogramma's gebruiken.

De `UserControls` leveren het tekenvenster met selectie, zoom en meten.

> De library is licentieplichtig: `DXFConversion.License.SetKey(...)` staat in de
> `Main()` van elk machineprogramma.
