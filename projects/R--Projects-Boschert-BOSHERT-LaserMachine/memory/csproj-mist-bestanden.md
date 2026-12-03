---
name: csproj-mist-bestanden
description: "Het echte HMI-project is \"BoschertCNC - WithLib.csproj\", niet BoschertCNC.csproj (die is verouderd)"
metadata: 
  node_type: memory
  type: project
  originSessionId: a35bbb87-9a6b-4bae-9e46-0dffa16b2c94
  modified: 2026-08-03T19:19:41.617Z
---

De HMI wordt gebouwd met **`BoschertCNC - WithLib.csproj`** (solution `BoschertCNC - NewErrors.sln`), ~407 `<Compile>`-entries.

`BoschertCNC.csproj` — waar `BoschertCNC.sln` naar verwijst en wat CLAUDE.md noemt — is **verouderd**: ~318 entries, mist bestaande bronbestanden (o.a. `9_Main\Frm_RunForm_Machine_PortalLoader.cs`, `8_Communication\LaserMachine\SOMM_ET_LoaderConfiguration.cs`) en verwijst naar 14 bestanden die niet meer bestaan (`9_Main\Frm_RunForm_Machine.cs`, `UC_Maintenance_Laser_OLD.*`, `Resources\UIStrings.resx` staat in werkelijkheid in `Resources\Languages\`). `msbuild BoschertCNC.sln` faalt daardoor met MSB3041/MSB3552.

**Why:** een nieuw .cs-bestand alleen in `BoschertCNC.csproj` zetten geeft "type bestaat niet"-fouten bij de gebruiker, want dat project wordt niet gebouwd.

**How to apply:** voeg nieuwe bronbestanden toe aan **`BoschertCNC - WithLib.csproj`** (eventueel ook aan `BoschertCNC.csproj` voor consistentie). Om C#-wijzigingen te verifiëren zonder Visual Studio: genereer een csc-responsefile uit de `<Compile Include>`-lijst van het WithLib-project, met `/r:` naar alle dll's in `bin\Debug` (behalve `SglW32/64.dll`, die zijn native) plus de .NET 4.5.2 reference assemblies, en draai `MSBuild\Current\Bin\Roslyn\csc.exe`. Dat compileert schoon.
