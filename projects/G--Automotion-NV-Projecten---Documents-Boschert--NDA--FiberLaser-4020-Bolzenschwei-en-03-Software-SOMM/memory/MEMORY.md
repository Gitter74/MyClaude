# Project Memory — Boschert FiberLaser 4020 Bolzenschweißen (SOMM)

## Key Preferences
- **Always use CODESYS Server MCP tools** for all PLC code operations (GetCode, WriteCode, ChangeCode, FindInCode, Compile, etc.)
- Do NOT use file-based editing for PLC code — work through the MCP server
- **When reviewing a block**: First read the complete block via GetCode, make adjustments, then write the complete block back via WriteCode. Only fall back to FindInCode + ChangeCode if the block is too large for GetCode/WriteCode.

## Project Info
- Path: `G:\Automotion NV\Projecten - Documents\Boschert (NDA)\FiberLaser 4020 Bolzenschweißen\03_Software\SOMM`
- Type: CODESYS PLC project (Bolzenschweißen / stud welding machine)

## Gotchas / lessons
- [Diagnostics 'invalid' = gelatchte lib-bug](project_diagnostics_plist_latched_invalid.md) — één cyclus i_stDiagnostics.pList=0 latcht 'structure invalid', reset nooit; pExtended=0 mag
- [Multiline edits grote POU's via MCP](reference_mcp_multiline_edits_runscript.md) — ChangeCode faalt op CRLF/multiline; RunScript-output niet gecaptured → schrijf naar bestand + Read; `textual_implementation.replace()`
- [Page fault G_ifSercos.State](project_page_fault_g_ifsercos.md) — na download zonder Sercos-ring; guard met `IF (G_ifSercos=0) THEN RETURN`, NIET met xVirtualMode (moet in virtuele mode draaien)
- CMD-struct → FB_AXIS_CMD_TPL: writes worden method-calls, reads blijven property. Zie skill `codesys-cmd-tpl-migratie`.
- [Project opent [Read-only]](feedback_project_readonly_lockfile.md) — lock-bestand `.project.~u`; nooit met FileShare.None testen; ReparsePoint ≠ online-only
- [CADCAM loader-records HOLD_PART/STACK_PART](reference_cadcam_loader_records.md) — routing op (-MODEL …); cupnr = vacuümuitgangnr (45-47 → awSuction[1].11-.13); CODESYS ziet het bestand nooit, enkel G-codes 410/411

- [AddToList2 = apart diagnosekanaal](reference_addtolist2_diagnostics.md) — zit in project-lokale FB_Diagnostics2 onder 0000000000_ToDo, niet in de library; FindInCode vindt hem niet; guard-regels

- [Geen online zicht → meteen melden](feedback_meld_direct_geen_online_zicht.md) — eerst online-check, eerste zin; geen giswerk over live waarden
- [Skills → lokale Skills-map](feedback_skills_in_lokale_skills_map.md) — alle project-skills in `SOMM\Skills\Boschert-...--naam\` (projectmap)

## Active work
- [Loaderfout tijdens cyclus: wachten/stoppen (52301)](project_loader_error_wait_52301.md) — 990000=DONE niet fout; WaitLoaderCommand/ReadyFor gebouwd + compileert, NIET opgeslagen/getest; 52302 volgt na akkoord; oude tWait-timers in methode-VAR werken niet
- [PortalLoader-integratie 52301 vs 52302](project_portalloader_52301_integratie.md) — grondige analyse 17-07-2026: kopieerslag goed, gat zit in aansturing (IO-mapping, homing nooit gestart, i_etMode, 4x [Laser]/[Portal])
- [FB_CrashDetection — current state and session history](project_fb_crash_detection.md) — inhibit logic refactor + EMCY fix, needs download & test
- [ST_GlobalCmd [All]-index fix](project_stglobalcmd_all_index_fix.md) — command-arrays terug [1..2], [All]→Laser/Portal; compileert, nog UpdateGlobalCmdBits handmatig deleten + downloaden/testen
- [Fiber→Combi merge 313xxx](project_fiber_combi_merge_313xxx.md) — CMD-migratie + gedupliceerde 313200-handler gefixt; compileert; nog machine-beslissingen open + SaveProject/downloaden/testen
- [Combi deuren + nozzle-deadlock 52301](project_combi_deuren_nozzle_52301.md) — lrRequiredNozzle wordt nooit geschreven → loader wacht eeuwig op nozzlewissel (fix nog toe te voegen); PRG_Door links + nieuw PRG_DoorRechts, compileert+opgeslagen
- [Combi loader-messagebox leeg](project_combi_loader_messagebox_transstrings.md) — ontbrekende sMessage_PL/sStatus_PL kopieerregels in PRG_COMM.TransStrings; toegevoegd, compileert, opgeslagen, nog downloaden/testen
- [Combi stCommand.xStopLoader werkt niet](project_combi_stoploader_missing_handler.md) — hele Stop-only-laser/loader-handler ontbrak in PRG_PC_Commands vs 52302; fix toegevoegd + compileert, maar NIET opgeslagen (project read-only)
- [Loader links/rechts configureerbaar](project_loader_left_right_config.md) — etLoaderConfig stuurt enkel de tekening; PortalX-frame hangt aan de loader; Bolt1=linkerkant plaat, Bolt2=rechterkant; PLC op links gezet + C# gebouwd, nog visueel testen
- [Diagnose-uitbreiding AddToList2 (52301)](project_diagnose_uitbreiding_52301.md) — 236 logregels, hele project gedekt incl. ExecuteCode/CheckCode/CrashDetection; compileert+opgeslagen; nog downloaden/testen; 52302 moet nog; 3 bugs gevonden niet gefixt
- [GCodeMotion blijft busy na afgewerkte job (52301)](project_gcodemotion_stuck_busy_localmotionrequest.md) — q_stFeedback.xLocalMotionRequest blijft TRUE, nergens in bron geschreven; oorzaak (stale waarde vs. force) nog niet bevestigd

- [Stop Y-Y2: stempel nog in plaat (race InPosition)](project_stamp_inposition_race_y_y2.md) — 17-11-2026; fix in Execute + positiecheck 505035/505040; compileert+opgeslagen, nog downloaden/testen

- [Vertaaltabel te klein + WSTRING-tabel verspild (52301)](project_translation_table_too_small_52301.md) — 1500 plaatsen, 1892 nodig → Loader-teksten weg; G_awsTranslationList 447 kB ongebruikt; niets aangepast

## Reference
- [Library-broncode inzien via 2e instantie](reference_open_library_source_via_second_instance.md) — OpenProject accepteert .library-pad rechtstreeks; zo lees je bv. PRG_GCodeMotion
- [Extra headless LogicBuilder+MCP-instantie opstarten](reference_headless_logicbuilder_launch.md) — exact commando + paden voor deze machine (V2.2 voor 52301)
