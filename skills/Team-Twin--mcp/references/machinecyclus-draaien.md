# Model openen, een machinecyclus laten draaien, nakijken en stoppen

Stappen 2-7 van werkwijze 1 (stap 1, het genereren: [model-genereren.md](model-genereren.md)). Relatieve paden
(`gen\…`, `scripts\…`) staan onder `Programs\TwinMCP\` in AUT_Claude.

## 2. Openen

`twin_open {model}` (of meteen `twin_generate {…, start:true}`): stopt de Twin die de MCP zelf startte en opent het
model; wil je beelden, geef `gui:true`. Zonder venster duurt dat ±15 s, met venster ±30 s. Kijk naar `laag2` in het
antwoord; staat er "niet bereikbaar", lees de `opmerking` (meestal staat de scriptvraag open). Geen File → Open in
Twin: de simulatie start dan niet, en een model met laag2 ≤ 0.14 laat laag 2 bij het oude model.

## 3. De PLC naspelen

De simulatie loopt al met `twin_open`; anders `twin_scene {actie:"start"}`.

- `twin_io` toont de signalen met hun index.
- `twin_set_input {symbol, value}` schrijft een signaal, bv. `Forward` true. Neem de naam over uit `twin_io`.
  Een band krijgt **geen** prefix (`Forward`, `Feed`, `Blocked`): bij meerdere banden schrijft een symbool ze allemaal,
  tenzij je `index` geeft of per band eigen `signals` in de spec zet. Een portaal (`Portaal X`) en een eater
  (`Eater_1_Count`) krijgen wel hun naam ervoor.
- `twin_feed {assembly}` geeft een pakket op een band; een `loadFeeders[]`-feeder voed je met een puls op `<naam> Feed`.
  `twin_loads` en `twin_events {since}` laten zien wat er gebeurde. De posities van `twin_loads` gebruiken dezelfde
  assen als de generator: z omhoog, het middelpunt van het pakket, in m.
- **Grijpen** (sinds laag2-0.8): Twin kent zelf geen grip. `twin_grip {body:"<gripper>"}` zet het dichtste pakket
  (binnen 0,25 m van de oorsprong van het lichaam) vast; het volgt die gripper tot `twin_release {body}`, en valt
  dan. Een CAD-bak zonder `collision` botst niet: het pakket valt tot op de vloer. Meerijden: `twin_carry {parent, child, dz}`.
- **Bewegen en wachten** (sinds laag2-0.9): `twin_move {to:{"Portaal X":814,"Portaal Z":320}, speed:400}` beweegt
  assen samen met een profiel op simulatietijd en wacht tot ze er zijn; `twin_wait {signal:"Blocked", value:true,
  timeout:15}` of `{seconds}`; `twin_rule {set:"Forward", when:"Blocked", value:false}` laat een stukje PLC-logica
  elke stap meelopen. Schrijf geen eigen node-script meer dat setpoints streamt. Delen inputs een symbool (carriers
  "Axis"), kies er één met `"Axis#<index>"` (index uit `twin_io`, sinds laag2-0.12). Getallen mogen met punt of komma.
- **Een P-robot naar een punt** (sinds laag2-0.14): `twin_robot_moveto {robot:"P1", x, y, z, rot}` beweegt de gripper
  in een rechte lijn naar een wereldpunt (of `frame:"local"`), met de IK in laag 2; `twin_robot_tcp {robot}` leest
  gewrichten en gripperpositie, met `ik:{x,y,z}` rekent hij enkel de hoeken uit. In `twin_run`:
  `{moveto:{robot, x, y, z, rot}, speed}`. Geen IK voor T-robots, scara's of cobots: daar schrijf je de gewrichten zelf
  met `twin_move`. Een doel buiten bereik geeft meteen een fout met de restfout.
- **Multicarrier-trein** (28-10-2026): geef elke carrier eigen `signals` (`C1 Axis`, …), zet in de setup eerst elke Axis
  met `set` op zijn beginstand (de inputs starten op 0), beweeg de trein met één `move` op alle carriers (speed =
  snelheid per carrier × √n) en laat de Axis boven de baanlengte oplopen (Twin wrapt). Een pakket dat op een carrier
  gelegd is, bind je met `twin_grip {body:"MC_Carrier_n"}` aan de carrier: zo rijdt het mee, ook door de bocht; door
  wrijving alleen schuift het eraf. Gewrichtshoeken voor een P-robot boven een punt: `node scripts\robot-ik.mjs x y z
  --world` (laag 2 kent geen IK). Voorbeeld: `gen\voorbeelden\run_demomachine_trein.json`. Een opzetstuk (houder) op
  elke carrier: `carriers[].tool.cad`, zie [model-genereren.md](model-genereren.md).

## 4. Een cyclus laten draaien: `twin_run`

Zet regels, setup, de stappen van één cyclus en teardown in één JSON; het verslag geeft iteraties, simulatietijd per
iteratie, grips, timeouts, asserts, tellers en een log. Voorbeeld (getoetst 28-10-2026, 12/12):
`Programs\TwinMCP\gen\voorbeelden\run_pick_place.json`. Patronen:

- wachten op een pakket met een waakhond: `{wait:"Blocked", value:true, timeout:15, onTimeout:[{pulse:"Feed"}], retries:3}`
- afleggen in een raster: `grid:{X:[…], Y:[…]}` en `{move:{"Portaal X":"$X-90","Portaal Y":"$Y"}}`
- een mislukte grip slaat de rest van de iteratie over: `{grip:"…", onFail:"skip"}`
- nakijken op het einde: `{assert:"Eater_1_Count", value:0}` en (met venster) `{screenshot:"einde", view:"iso"}`

Langer dan een paar minuten: `background:true`, dan `twin_run_status {run}` (met `stop:true` om af te breken).
Op `twin_time {scale:3}` loopt alles juist mee, want laag 2 rekent op simulatietijd.

## 5. Zelf kijken (enkel met venster)

`twin_screenshot {view:"iso"}` geeft het beeld terug. `view` = iso, front, side of top over het hele model; `zoom`
(bv. 0.5) en `x/y/z` (doelpunt, m) zoomen in, bv. op de bak. Doe dat na elke wijziging aan de indeling en na een
cyclus, voor je de gebruiker zegt dat het klopt.

## 6. Bewaren

Bewaren zoals Twin het zelf schrijft kan **enkel met venster en met een stilstaande simulatie**
(`twin_open {gui:true, autostart:false}`; met `-autostart` geeft Twin "Scene saving is not allowed in current state"):
`twin_start {model, gui:true, extraArgs:["-webapi"]}` (±60 s) → `twin_save {path}` → `twin_stop`.

## 7. Stoppen

`twin_stop` (enkel de Twin die deze MCP startte).

Een reset (`twin_scene reset`) wist de pakketten en zet de tijd op 0.
