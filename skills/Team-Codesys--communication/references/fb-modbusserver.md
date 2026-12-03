# FB_ModbusServer (`AUT_ModbusTCP_PD`)

Uit de broncode van `AUT_ModbusTCP_PD` 2.0.2.0. Kijk bij een nieuwere versie de handtekeningen
na in de lib.

## Interface

| Input | Betekenis |
|---|---|
| `i_xEnable` | server aan |
| `i_uiPort` | TCP-poort, default 502 |
| `i_sName` | naam in diagnostiek en foutmeldingen |
| `i_stDiagnostics` | diagnostiekstructuur van het project |
| `i_tConnectionTimeout` | sluit een client die zo lang niets stuurt; `T#0S` = uit |

| Output | Betekenis |
|---|---|
| `q_xActive` | server ingeschakeld |
| `q_xConnectionActive` | minstens één client verbonden |
| `q_asConnectedIP` | IP's van de verbonden clients |
| `q_xMaxClientsReached` | maximum aantal clients bereikt |
| `q_stFeedback` | tellers: berichten in/uit, aantal verbindingen |
| `q_sStatus`, `q_xError`, `q_sError`, `q_stErrorInfo` | status en fout (AUT-foutsysteem) |

## Datapointers

```iecst
AddDataPointer(
	i_iUnitID				:= 254,						//<0 = niet filteren op unit-id
	i_sIPAddress			:= '',						//'' = elke client
	i_pData					:= ADR(G_stMachine),
	i_dwDataSize			:= SIZEOF(G_stMachine),		//in BYTES
	i_pstFeedback			:= ADR(stFeedbackMachine),	//optioneel
	i_pstAuthorisationList	:= 0)						//optioneel
	: INT	//index van de datapointer (0 = fout, zie q_sError / fout van de FB)
```

- `AddDataPointerRW(...)` is dezelfde methode met een apart lees- en schrijfgebied
  (`i_pData_Read`, `i_pData_Write`). `AddDataPointer` gebruikt hetzelfde gebied voor beide.
- Unit-id en IP-adres mogen niet allebei leeg zijn (unit-id < 0 én IP '' = fout). Unit-id > 255 = fout.
- Maximaal `GPL_ModbusTCP.Gp_iMaxNumberOfDataPointers` (default 50) datapointers en
  `Gp_iMaxNumberOfClients` (default 30) clients. Eén bericht = max. 4000 woorden.
- Ondersteunde functiecodes: 3 (lezen), 6 (één woord schrijven), 16 (schrijven), 23
  (schrijven+lezen) en 116 (Automotion-specifiek geoptimaliseerd schrijven, gebruikt door de
  C#-communicatie).
- Een aanvraag buiten het bereik van een datapointer geeft exception 2; geen passende
  datapointer geeft exception 4.

### Scheiden met een unit-id of een offset

```iecst
//Eigen unit-id per structuur: elke structuur begint op Modbus-adres 0
iDpMachine := fbModbusServer.AddDataPointer(i_iUnitID:=254, i_sIPAddress:='', i_pData:=ADR(G_stMachine),   i_dwDataSize:=SIZEOF(G_stMachine));
iDpErrors  := fbModbusServer.AddDataPointer(i_iUnitID:=251, i_sIPAddress:='', i_pData:=ADR(G_stErrorList), i_dwDataSize:=SIZEOF(G_stErrorList));

//Zelfde unit-id met een offset (in WOORDEN): G_stB begint op Modbus-adres 5000
iDpA := fbModbusServer.AddDataPointer(i_iUnitID:=1, i_sIPAddress:='', i_pData:=ADR(G_stA), i_dwDataSize:=SIZEOF(G_stA));
iDpB := fbModbusServer.AddDataPointer(i_iUnitID:=1, i_sIPAddress:='', i_pData:=ADR(G_stB), i_dwDataSize:=SIZEOF(G_stB));
fbModbusServer.ShiftModbusAddress(i_iDataPointerIndex:=iDpB, i_dwOffset:=5000);
```

- De offset is in woorden. Kies hem groter dan het einde van de vorige structuur
  (`offset_vorige + SIZEOF(vorige)/2`), met marge om die structuur later te laten groeien.
- Bij een offset vul je in Som2Modbus `AT %MW<offset>` in met dezelfde `UnitId=`. Bij een eigen
  unit-id is dat `AT %MW0`.
- **Multichannel:** meerdere datapointers met dezelfde unit-id, dezelfde offset en zonder
  IP-adres krijgen elk een andere client toegewezen (één gebied per verbonden client).
  Wil je dat niet, geef dan nooit twee pointers dezelfde unit-id én offset.

### Opzetten en vernieuwen

```iecst
//PRG_COMM (eigen communicatietaak)
fbModbusServer(i_xEnable:=TRUE, i_uiPort:=502, i_sName:='HMI server', i_stDiagnostics:=G_stDiagnostics);

IF (xInitMB) THEN
	fbModbusServer.ClearDataPointers();
	iDpMachine := fbModbusServer.AddDataPointer(i_iUnitID:=254, i_sIPAddress:='', i_pData:=ADR(G_stMachine), i_dwDataSize:=SIZEOF(G_stMachine));
	//... de andere structuren
	dwLastSizeMachine := SIZEOF(G_stMachine);
	xInitMB := FALSE;
ELSIF (dwLastSizeMachine <> SIZEOF(G_stMachine)) THEN
	//structuur gewijzigd na een online change
	fbModbusServer.UpdateDataPointer(i_iIndex:=iDpMachine, i_pData:=ADR(G_stMachine), i_dwDataSize:=SIZEOF(G_stMachine));
	dwLastSizeMachine := SIZEOF(G_stMachine);
END_IF
```

- De datapointer bewaart het adres van de structuur. Na een online change die de structuur
  verplaatst of van grootte verandert, wijst hij naar het oude gebied.
- In de bekeken projecten zijn er twee manieren: per structuur de grootte vergelijken en
  `UpdateDataPointer(index, ADR(...), SIZEOF(...))` oproepen (zoals hierboven), of een
  `xInitMB`-vlag die bij een online change opnieuw TRUE wordt, zodat alles opnieuw geregistreerd
  wordt (PacDrive-template, zie [[Team-Codesys--project-framework]]).
- `ClearDataPointers` wist alle datapointers (en hun feedback).

## Feedback en beveiliging per datapointer

- **Feedback** (`ST_ModbusDataPointerFeedback`): `xConnected`, `sConnectedIPAddress`,
  `iMsgInterval` / `iMaxMsgInterval` (ms tussen berichten), `sLastConnectionTime`, `sMessage`.
  Handig om te zien of de HMI/PC deze structuur echt pollt.
- **IP-filter**: `i_sIPAddress` = enkel deze client krijgt deze datapointer.
- **Schrijfrechten** (`ST_ModbusAuthorisationList`): `asWriteEnable_IP[1..20]` +
  `iNrOfWriteEnable`. Enkel die IP's mogen schrijven.
- **Expert**: `SetReadInterface` / `SetWriteInterface` met `ITF_NotifyMBTCP_Read` /
  `ITF_NotifyMBTCP_Write`, om een melding te krijgen bij elke lees- of schrijfopdracht.

## Valkuilen

- **`i_dwDataSize` is in bytes** (`SIZEOF`). De offset van `ShiftModbusAddress` is in woorden.
- Twee datapointers met dezelfde unit-id en overlappende adressen: de eerste passende wint.
  Controleer bij elke nieuwe structuur dat er geen overlap is, ook in Som2Modbus (die meldt
  "overlaps with" na de conversie).
- Op M2xx is de ontvangstbuffer 2048 bytes, op PacDrive 4096 (de FB kiest zelf).
