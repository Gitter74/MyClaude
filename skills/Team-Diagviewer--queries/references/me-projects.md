# DiagViewer — Machine Expert-projecten (Automotion-framework)

Naslag bij de SKILL.md van [[Team-Diagviewer--queries]].

De `Header` is de (korte) naam van de module die logt. Daar gelden een paar extra regels:

- **De tokenizer splitst `Header` op spaties, niet op `_`.** `header:u10_2` vindt `U10_2` én
  `U10_2 TRAJ Points`, maar niet `U10_2_DELTAIN_X`; daarvoor `header:u10_2*`.
- **Hulp-FB's loggen onder hun eigen weergavenaam**, niet onder die van de module:
  `Belt stopper (C9_8)`, `Stopper Lift1`, `MSG HANDLER 1` (operatormeldingen). Een exacte
  header met spaties of haakjes vraag je op als phrase: `header:"belt stopper (c9_8)"`;
  een familie met `header:stopper*`.
- **Robot-units loggen hun traject** onder `<module> TRAJ Points|Calc|Loaded|Execute|Executed`.
  De naam is de **modulenaam, niet de robotnaam**: de base code zet
  `st<Robot>.TRAJ.i_stConfig.sModuleName := iq_rstStandardModuleItf.i_sModuleName` (dezelfde naam als `fbDiag`),
  dus `stR1_Xyz` in U1_PNP logt als `U1_PNP TRAJ Execute`. Controleer het per project in de module z'n
  `Base_Logic_active` (zoek `TRAJ.i_stConfig.sModuleName`) als je twijfelt. De header wordt op ~19 tekens
  afgekapt (`Conveyor (M9_2_Conv`): bij een lange modulenaam valt `TRAJ` weg, vraag dan `header:<module>*` op.
  - Stappen, breakpoints en statusteksten zonder de ruis: `NOT header:*traj*`.
  - **Maar gaat de vraag over wat de robot fysiek deed** (iets laten vallen, rare beweging, stilstaan op een
    rare plek): lees de stapregels **samen met** de TRAJ-regels (`header:*raj*`, kort venster). Die geven de
    doelcoördinaten, de break-ID's (= de breakpoints van de unit), `Abort robot` / `Reset all` en
    `CONTINUE (NOT) IN BREAKPOSITION`. Voorbeeld: pas daarmee werd duidelijk dat een robot boven de tray
    stond toen de grijper openging (retry-logica in de plaatsstap) — met traj uitgefilterd was dat gemist.
- **Tijdstip van een operator:** kan een minuut of meer afwijken (gemeld 15:17:08, gelogd 15:15:50). Zoek een
  paar minuten rond het gemelde tijdstip en herken het event aan wat er gebeurde, niet aan de seconde.
- **Wildcards en phrases op de Message** (gezien 2026-09-30, oorzaak niet bewezen): `*CLEAR*` (hoofdletters)
  en de phrase `"Product still in rotating device"` gaven 0, terwijl de losse woorden met AND
  (`retry AND pickRotatingDevice`) de regels wel vonden. Vermoedelijk: wildcardtermen worden niet naar
  kleine letters omgezet (schrijf ze in kleine letters), en stopwoorden (`in`) breken een phrase.
  Bij twijfel: losse, zeldzame woorden met AND.
- **Stappen:** `header:<unit> AND stepnr` geeft enkel de stapwissels (`StepNr changed a -> b`);
  robot-units hebben daarnaast `Breakpoint changed:` en `BreakStep changed:` (het tweede
  stapniveau, zie de unit z'n `ExecuteBreakpoint`).
- **Oorsprong van een reden of melding terugvinden:** zoek het component-token met wildcards
  (`*C20_2*`, `*S9_34*`) over een breed venster en zoek de **eerste** regel; alle latere zijn
  vaak kopieën door andere units.
