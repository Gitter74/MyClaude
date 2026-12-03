---
name: project-page-fault-g-ifsercos
description: "Page fault na download = G_ifSercos.State op niet-toegekende interface; guard met IF (G_ifSercos=0) THEN RETURN, NIET met xVirtualMode"
metadata: 
  node_type: memory
  type: project
  originSessionId: 69718f6f-540a-4e66-9480-e1c29af53aeb
  modified: 2026-07-23T13:13:19.129Z
---

Page fault `AUT_SIIIComm.PRG_SercosIIICommunication : G_ifSercos.State` na een **download** (koude start) zonder werkende Sercos-ring — bv. op kantoor. De library dereferencet zijn eigen globale interface `G_ifSercos`; is die nog niet toegekend, dan is `.State` een vtable-call op adres 0.

**Sercos-communicatie moet ook in virtuele mode draaien** (beslissing Bart, 2026-07-23). De guard `IF (PCComm.System.xVirtualMode) THEN RETURN;END_IF;` die 52302 (Fiber) in `PRG_SercosIIIComm` heeft staan is daarom **niet** de gewenste oplossing — die stond in de Combi bewust uitgecommentarieerd. Bovendien dekt hij de eerste cycli niet af, want `xVirtualMode` is dan nog FALSE.

Juiste patroon (stond al in het project, in `0000000000_ToDo;PRG_SercosComm`; op 23-07-2026 overgenomen in `Application;9_Main;PRG_SercosIIIComm`):
```
tSercosStarted();   //Ton := (in:=TRUE, PT:=T#2S)
IF (tSercosStarted.IN=TRUE) AND (tSercosStarted.Q=FALSE) THEN RETURN;END_IF;
IF (G_ifSercos=0) THEN RETURN;END_IF;
AUT_SIIIComm.PRG_SercosIIICommunication();
```
De 2 s vertraging is nodig omdat de controller eerst de cyclustijden moet zetten. De nullcheck breekt Sercos niet: de library kent `G_ifSercos` zelf toe.

**Why:** dit kostte een halve zoektocht omdat de fout na een codewijziging kwam en er dus naar de wijziging gekeken werd; de trigger was de download zelf.

**How to apply:** bij een page fault eerst `GVL_ImplicitChecks` uitlezen — staan alle tellers op 0, dan is het geen bounds/div0/nullpointer die de implicit checks vangen, maar een deref in een library. Zie [[project-combi-deuren-nozzle-52301]].
