# Voorbeeld: opbouw van de communicatiestructuren

Neutrale namen; de indeling volgt wat in onze projecten gangbaar is. Pas de onderdelen aan de
machine aan.

## Hoofdstructuur

```iecst
TYPE ST_Machine :
STRUCT
	uiStartCheck	: UINT := 12345;			//client controleert het beginadres
	stSettings		: ST_MachineSettings;		//alle machine-settings, naar file bewaard
	stStatus		: ST_MachineStatus;			//PLC -> HMI/PC
	stCommand		: ST_MachineCommand;		//HMI/PC -> PLC
	stUnitA			: ST_Machine_UnitA;			//een onderdeel met eigen status/commando's
	stUnitB			: ST_Machine_UnitB;
	uiEndCheck		: UINT := 54321;			//client controleert de grootte
END_STRUCT
END_TYPE

TYPE ST_MachineSettings :
STRUCT
	sMachineName	: STRING(39);
	stMechanics		: ST_MachineSettings_Mechanics;
	stCycle			: ST_MachineSettings_Cycle;
	stTimings		: ST_MachineSettings_Time;
	stOptions		: ST_MachineSettings_Options;
	//nieuwe velden achteraan in de juiste substructuur
END_STRUCT
END_TYPE
```

- `stSettings` zit in `ST_Machine`, maar is één afgesloten geheel: de HMI/PC leest het in zijn
  geheel en het wordt in zijn geheel naar file bewaard.
- Een tweede soort settings (bv. voor een optie) wordt een eigen structuur met eigen file, en
  kan in een eigen hoofdstructuur zitten (`G_stMachineOptionX : ST_Machine_OptionX` met daarin
  `stSettings : ST_MachineSettings_OptionX`).

## Losse structuren naast de hoofdstructuur

| Structuur | Waarom apart | Datapointer (voorbeeld) |
|---|---|---|
| `G_stMachine : ST_Machine` | hoofdstructuur | unit-id 254 |
| `G_stMachineOptionX : ST_Machine_OptionX` | enkel als de optie aanwezig is | unit-id 240 (enkel registreren als de optie actief is) |
| `G_stErrorList : ST_ErrorList` | wordt maar gelezen als nodig | unit-id 251 |
| `G_stExtendedCommand : ST_ExtendedComm` | commando's die af en toe gegeven worden | unit-id 200 |
| `G_stMachineIOT : ST_Machine_IOT` | statistiek, traag gelezen | unit-id 220 |

De nummers zijn een voorbeeld: er is geen vaste nummering. Wel: geen overlap, en 250/255 vrij
als het project ook `AUT_PD3Control` gebruikt.

In Som2Modbus wordt dat bv.:

```
G_stMachine         AT %MW0 : ST_Machine        |UnitId=254
G_stErrorList       AT %MW0 : ST_ErrorList      |Read=0 Write=0 UnitId=251
G_stExtendedCommand AT %MW0 : ST_ExtendedComm   |Read=0 Write=0 UnitId=200
```

Zie [[Team-Som2Modbus--conversion]] voor de opties (`Read=`, `Write=`, `Auto=`, `Group=`).
