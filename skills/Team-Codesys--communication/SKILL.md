---
name: Team-Codesys--communication
description: Hoe we PLC-communicatie met HMI of PC opzetten - communicatiestructuren (ST_Machine met settings/status/command), wat samen in één structuur hoort, en FB_ModbusServer met een unit-id of adresoffset per structuur.
when_to_use: Nieuwe of gewijzigde communicatiestructuur (ST_Machine, ST_MachineSettings), FB_ModbusServer/AddDataPointer, unit-id of ShiftModbusAddress kiezen, Modbus-overlap, structuur naar HMI of PC.
---

# Communicatie PLC - HMI/PC

Hoe een project zijn data openzet voor een HMI (Schneider) of een PC-programma. De keten:

```
PLC-structuren ──FB_ModbusServer──▶ Modbus TCP ──▶ HMI (Vijeo/EOTE) of PC-programma (C#)
      │                                                  ▲
      └──(export)──▶ Som2Modbus ──▶ importbestand HMI / C#-communicatieklasse
```

Som2Modbus zelf (invoerlijst, uitvoertypes, uitlijning, dummies): [[Team-Som2Modbus--conversion]].
Library: `AUT_ModbusTCP_PD` (catalogus: [[Team-Codesys--aut-libs]]). Naamgeving:
[[Team-Codesys--naming-conventions]].

## De structuren

- Meestal is er één hoofdstructuur **`G_stMachine : ST_Machine`** met substructuren:
  `stSettings : ST_MachineSettings`, `stStatus`, `stCommand`, en een substructuur per onderdeel.
- **Wat samen hoort, zit in één structuur.** De machine-settings staan altijd samen in
  `ST_MachineSettings` (met substructuren). Die structuur wordt als geheel naar file bewaard en
  als geheel door de HMI/PC gelezen.
- **Meerdere soorten settings** (bv. een basismachine en een optie) mogen elk een eigen
  structuur zijn, elk met een eigen file.
- **Aparte structuren naast `G_stMachine`** voor wat samen hoort maar los staat van de machine,
  of wat maar af en toe gelezen of geschreven wordt (foutenlijst, extra commando's,
  configuratie, IOT-gegevens, ...). Zo hoeft de client niet alles te pollen.
- **Aanbevolen, niet verplicht:** begin elke communicatiestructuur met
  `uiStartCheck : UINT := 12345;` en eindig met `uiEndCheck : UINT := 54321;`. Zo controleert
  de client of hij op het juiste adres leest en of de grootte klopt.
- De uitlijnregels (even aantal bytes, groeperen per grootte) staan in
  [[Team-Som2Modbus--conversion]]: Som2Modbus rekent de adressen zelf uit, dus een structuur
  die daar niet aan voldoet, schuift aan de client-kant op.

Een voorbeeldopbouw: [references/structure-layout.md](references/structure-layout.md).

## FB_ModbusServer

- Eén instantie per serverpoort (standaard 502), elke cyclus opgeroepen in een **eigen
  communicatietaak** (bv. `PRG_COMM`, 10 ms).
- Elke structuur wordt een **datapointer**:
  `AddDataPointer(i_iUnitID, '', ADR(G_stX), SIZEOF(G_stX), ...)`.
- **Structuren mogen niet overlappen.** Geef elke structuur ofwel een **eigen unit-id**
  (elk begint op adres 0), ofwel dezelfde unit-id met een **adresoffset**
  (`ShiftModbusAddress(index, offset in woorden)`) die voorbij de vorige structuur ligt.
- Er is **geen vaste nummering** van unit-id's. Gebruikt het project ook `AUT_PD3Control`, hou
  dan **250 en 255** vrij: die gebruikt PD3Control zelf (het werkt intern ook met
  `FB_ModbusServer`).
- **Unit-id en offset moeten dezelfde zijn in de PLC en in Som2Modbus** (`UnitId=` en
  `AT %MW<offset>` op de regel van die structuur).
- Ook op M-controllers (M241, M251, M262, ...) gebruik je `FB_ModbusServer`, geen vaste
  `%MW`-adressen.
- De datapointers bewaren het **adres** van de structuur. Na een online change die een structuur
  verplaatst of van grootte verandert, moet je de pointer vernieuwen (`UpdateDataPointer`) of
  alles opnieuw registreren. Zie de referentie.

API, voorbeeldcode, feedback en beveiliging: [references/fb-modbusserver.md](references/fb-modbusserver.md).

## Werkvolgorde bij een nieuwe of gewijzigde structuur

1. Structuur aanpassen of maken (DUT), volgens de regels hierboven.
2. Nieuwe structuur: globale variabele + `AddDataPointer` met een vrije unit-id of een offset
   die niets overlapt.
3. Exporteren en converteren met Som2Modbus, met dezelfde unit-id/offset
   ([[Team-Som2Modbus--conversion]]).
4. Het resultaat importeren in de HMI, of de C#-klasse in het PC-project zetten en herbouwen.
5. Settings: kijk na of het bewaren naar file de nieuwe velden meeneemt (dat mechanisme valt
   buiten deze skill).

## Referenties

| Bestand | Lees wanneer |
|---|---|
| [references/fb-modbusserver.md](references/fb-modbusserver.md) | Je de server opzet of een structuur toevoegt: inputs/outputs, `AddDataPointer`/`AddDataPointerRW`, unit-id vs offset, `UpdateDataPointer` na een online change, feedback per pointer, IP-filter en schrijfrechten, grenzen, foutcodes. |
| [references/structure-layout.md](references/structure-layout.md) | Je een communicatiestructuur ontwerpt: voorbeeld van `ST_Machine` en losse structuren met hun unit-id's. |

---
*Versie 1.0.0 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
