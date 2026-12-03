# Switch case — sjabloon (Automotion Coding Standards V6.0, §4 "Example")

Het voorbeeld uit het document (een screenshot in de .docx), overgenomen. Enige aanpassing: de
berichtstappen staan op `50000..50100` volgens de tekst van het document; het screenshot kwam uit een
ouder template met `55000..55100`. Gebruik dit als vertrekpunt voor elke nieuwe cyclus (module-FB,
actie of methode met een stappenmachine). De regels erachter staan in [style-rules.md](style-rules.md), "Switch case".

```iecst
REPEAT
	xRedo:=FALSE;
	uiCounter:=uiCounter+1;

(*- Logging ------------------------------------------------------------------------------------------------------------------------------------------------------------*)
	fbDiag(i_sName:=i_sName, i_stDiagnostics:=i_stDiagnostics);

(*- Messages -----------------------------------------------------------------------------------------------------------------------------------------------------------*)
	fbMsg(i_sHeader:=i_sName, iq_stMessages:=iq_stMessages);

(*- Check if cycle enabled ---------------------------------------------------------------------------------------------------------------------------------------------*)
	IF ((i_xEnable=FALSE)
		AND (uiStepNr>0)
		AND (uiStepNr<65000)) THEN
			uiStepNr:=65000;	(*Send cycle to stopping step*)
	END_IF

(*- Cycle --------------------------------------------------------------------------------------------------------------------------------------------------------------*)
	fbLogSteps(uiStepNr:=uiStepNr);

(*- Timer --------------------------------------------------------------------------------------------------------------------------------------------------------------*)
	IF uiStepNr<>uiPrevStepNr THEN
		tDelay.IN:=FALSE;
		xFirstLoopInStep:=TRUE;
	END_IF
	uiPrevStepNr:=uiStepNr;
	tDelay();

(*- Case ---------------------------------------------------------------------------------------------------------------------------------------------------------------*)
	CASE uiStepNr OF
		(*- Stopped ------------------------------------------------------------------------------------*)
		0: (*Stopped*)
			sStatus:='Stopped';
			(*Check if the unit may start*)
			IF (i_xEnable=TRUE) THEN
				sStatus:=FC_MakeText1('Start AutoMode {1}', i_sName);
				uiStepNr:=100;
			END_IF

		(*- Init ---------------------------------------------------------------------------------------*)
		100:
			sStatus:='Init done';
			uiStepNr:=1000;

		(*- Cycle --------------------------------------------------------------------------------------*)
		1000: (*Cycle*)

		(*- Messages -----------------------------------------------------------------------------------*)
		50000..50100: (*message active*)
			SUPER^.Base_Program_Messages(); uiReturnStepNrOk; uiReturnStepNrNo; uiReturnStepNrReset; (*To check fast what step it will return to*)

		(*- Stopping end of cycle ----------------------------------------------------------------------*)
		60000: (*Stop end of cycle*)
			sStatus:='Stopping end of cycle';
			uiStepNr:=60010;
		60010:
			sStatus:='End of cycle Done';
			uiStepNr:=65000;

		(*- Stopping unit ------------------------------------------------------------------------------*)
		65000: (*Take action for stopping the machine before going to step 0*)
			sStatus:='Stopping';
			(*Reset cycle messages, because the cycle no longer watches the answer*)
			IF udiLastMsgAdded>0 THEN
				fbMsg.ClearMessage(udiLastMsgAdded);
				udiLastMsgAdded:=0;
			END_IF

			(*Take action for stopping the machine before going to step 0*)
			uiStepNr:=65020;
			xRedo:=TRUE;

		65020: (*Reset variables*)
			sStatus:='Stopped';
			uiStepNr:=0;
	END_CASE

	fbLogSteps(uiStepNr:=uiStepNr);

(*- Outputs ------------------------------------------------------------------------------------------------------------------------------------------------------------*)
	q_xMessageActive:=xMessageActive;
	q_sState:=sStatus;

	xMessageActive:=FALSE;
UNTIL (xRedo=FALSE)
END_REPEAT
```

## Wat het sjabloon laat zien

- **`REPEAT … UNTIL (xRedo=FALSE)`**: zet een stap `xRedo:=TRUE`, dan wordt de volgende stap nog in
  dezelfde PLC-cyclus uitgevoerd (hier: 65000 → 65020).
- `uiCounter` bovenaan = de **running counter** waarmee je ziet of de FB aangeroepen wordt.
- Enable-check vóór de CASE stuurt elke actieve stap naar **65000** — nooit rechtstreeks naar 0.
- `fbLogSteps` **boven én onder** de CASE; `tDelay` + `xFirstLoopInStep` beheerd vóór de CASE.
- Elke stap heeft een **commentaar** achter het nummer, een lege regel ervoor en erna, en een
  blokscheider per fase.
- 65000 ruimt op (open berichten wissen, signalen resetten) zodat een herstart schoon begint.

## Stapnummers in bestaande projecten

- **Berichtstappen**: nieuwe templates gebruiken `50000–50100`. Oudere templates gebruiken
  `55000–55100`, met **55000/55020** als standaard berichtstappen — ook in guards zoals
  `(uiStepNr<55000 OR uiStepNr>55020)` in helper-FB's. Volg in bestaande code wat het project gebruikt;
  meng de twee niet binnen één project.
- **Stapgrootte**: +20 binnen een reeks. Tussen reeksen ("cyclusgebieden") zitten bewust gaten
  (0 → 100 → 1000, 60000 → 60010 in het screenshot); het nummer toont zo welke stappen samen één
  sequentie vormen.
