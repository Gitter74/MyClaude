---
name: Personal-Skills--skill-schrijven
description: Hoe een skill (SKILL.md) eruit moet zien in onze AUT_Claude-opzet - naamgeving, frontmatter, opbouw, en vooral het principe dat een skill zelfstandig leesbaar is en de aangeleverde brondata (tekening, tekstdocument, schema, foto, Excel) als tekst in zichzelf opneemt in plaats ernaar te verwijzen. Bevat een checklist en een omzetrecept voor afbeeldingen.
when_to_use: Gebruik telkens je een skill aanmaakt, herschrijft, splitst, reviewt of omzet uit aangeleverd materiaal - "maak een skill van dit", "zet deze tekening/tekst om naar een skill", "vorm dit om naar skills", "de skill verwijst naar een bestand dat ik niet meer wil gebruiken", "kan je de skill zelfstandig maken". Ook voor je een bestaande skill uitbreidt of nakijkt of hij nog aan de regels voldoet.
---

# Een skill schrijven - hoe hij eruit moet zien

## Kernprincipe: een skill staat op zichzelf

Een skill moet **volledig bruikbaar zijn zonder de bron waaruit hij gemaakt is**. De lezer (een latere Claude-sessie) mag niet gedwongen worden om een tekening te analyseren, een tekstdocument op te zoeken of een Excel te openen om de skill te begrijpen.

- **Alles wat nodig is om de vraag te beantwoorden staat in `SKILL.md` zelf**, in tekst.
- **Verwijs niet naar aangeleverde data** (tekening, foto, oorspronkelijke beschrijving, mailtje, Word/Excel) tenzij het echt niet anders kan. Een verwijzing "zie Machine.png" of "zie beschrijving.txt" is een teken dat de omzetting nog niet af is.
- **Wel toegelaten als aparte bestanden naast `SKILL.md`**: grote stukken die niet bij elk gebruik nodig zijn - lange codevoorbeelden, volledige tabellen van honderden regels, scripts, templates. Verwijs er dan expliciet naar met de voorwaarde wanneer je ze moet openen ("lees `voorbeelden/x.md` enkel als je een nieuwe X moet schrijven"). `SKILL.md` blijft ook zonder die bestanden begrijpelijk.
- **De bron (txt, png, pdf, xlsx, ...) hoort niet in de skillmap** en wordt in de skill **niet genoemd**: geen kopie ernaast, geen bestandsnaam in de tekst, geen "zie tekening", geen "brontekst van de gebruiker". Blijft de bron nodig als archief, laat ze dan waar ze staat (buiten de skillmap). Is er een kopie in de skillmap terechtgekomen, verwijder ze dan zodra de inhoud is uitgeschreven.

### Afbeeldingen en tekeningen omzetten naar tekst

Bekijk de afbeelding **één keer** en schrijf uit wat er te zien is, zodat niemand ze nog hoeft te analyseren. Neem op:

1. **Overzicht in één of twee zinnen**: wat stelt het voor, vanuit welk standpunt (bovenaanzicht, zijaanzicht, blokschema).
2. **Elementen en hun kleur/vorm/plaats**: elk getekend object, met positie relatief tegenover de andere ("laserkop links van de ponskop", "grijper 1 links van de plaat").
3. **Betekenis van kleuren en symbolen** in een tabel (rode lijn = X-as, ...).
4. **Assen, richtingen en nulpunten** expliciet (nulpunt links, positief naar rechts, ...).
5. **Wat beweegt en wat vast staat** - vaak het belangrijkste en het minst zichtbare op een tekening.
6. **Een ASCII-schema** als het de ruimtelijke verhouding verduidelijkt (in een codeblok).
7. **Een rekenvoorbeeld** (met getallen, als illustratief gemarkeerd) als er een omzetting of formule achter zit.
8. **Wat je afleidt maar niet zeker weet** apart benoemen ("afgeleid uit de tekening, niet geverifieerd").
9. **Tegenstrijdigheden tussen tekening en begeleidende tekst** vermelden en zeggen welke keuze je maakte.

Controleer daarna: kan iemand die de tekening nooit gezien heeft het schema naschetsen en de bewegingen voorspellen? Zo nee, ontbreekt er nog iets.

Voor tekstdocumenten, mails of Excel geldt hetzelfde: neem de **inhoud** over (herwerkt, gestructureerd, zonder ruis), niet de verwijzing.

## Verwijzen naar structuren uit een programma

Noem je in een skill een structuur, enum, GVL-variabele, POU of veld uit een programma (bv. `G_stClampPositions`, `CONFIG[].stMotion`, `ST_ExecuteUserGCode`), dan moet je **weten hoe die opgebouwd is en waarvoor ze gebruikt wordt**. Een naam overnemen uit een tekst of uit een eerdere skill zonder dat te weten geeft foute of lege uitleg.

- **Ken je de structuur niet**: controleer ze in de code (via de MCP: declaratie, en wie ze schrijft en leest), of verwijs naar een andere skill die ze al beschrijft (`[[andere-skill]]`) - na te hebben nagekeken dat die skill ze echt uitlegt.
- Leg in de skill uit wat de gebruiker nodig heeft: wat het veld betekent, eenheid, indexering en richting (bv. "klem 1 = vaste klem, van rechts naar links"), wie het vult en wanneer het geldig is of gewist wordt. Twee structuren die er hetzelfde uitzien maar verschillend gevuld worden (bv. een momentopname naast de live-waarde) horen expliciet uit elkaar gehouden.
- Kon je het niet nakijken? Zeg dat in de skill ("niet zelf doorgelezen") en noem geen veldnamen of waarden die je niet gezien hebt.

## Nakijkronde: niets zonder betekenis, niets ontbrekend, geen aannames

Lees de skill na het schrijven nog één keer **zonder de bron ernaast** en toets elke zin, tabelrij, label en elk symbool:

1. **Slaat het nog ergens op?** Een legenda-item, kolomkop, pijl, kleur, letter of "zie hierboven" die naar niets meer wijst (meestal een overblijfsel van de bron), moet weg of worden uitgelegd. Kleuren van een tekening zijn een label voor iets anders: schrijf het echte identificatiemiddel (asnaam, POU, plaats op de machine).
2. **Verandert het een antwoord of beslissing van de lezer?** Zo niet, dan is het ruis of herhaling.
3. **Is het volledig?** Ga na of er info ontbreekt, ook als die nooit in de aangeleverde bron zat: eenheden, richtingen, waar een instelling vandaan komt, wie iets aanstuurt, wat een schijnbaar overbodig element toch betekent.
4. **Geen aannames.** Twijfel je, dan bepaalt de code of de gebruiker het antwoord - niet jij.
   - Staat er iets in dat waardevol *kan* zijn maar dat niet is uitgelegd, of vermoed je dat er info ontbreekt: **vraag het de gebruiker** (interview) voor je het schrapt of invult, zodat er geen informatie verloren gaat.
   - Kan de code het beantwoorden (bv. waar een waarde vandaan komt), lees dan de code en zet het bevestigde erin.
   - Blijft iets onbeantwoord: zet het als "onbekend" of "niet bevestigd" in de skill; vul het niet met een gok, ook niet als "vermoedelijk".

## Plaats en naam

```
Skills\Team\<Categorie>\<Wortelmap>-<Categorie>--<naam>\SKILL.md      gedeeld (git)
Skills\Personal\<Categorie>\Personal-<Categorie>--<naam>\SKILL.md     prive
```

- Naam = `<Wortelmap>-<Categorie>--<skill>` (enkel streepje tussen mappen, dubbel voor de skillnaam), bv. `Personal-Boschert-LaserMachine--kinematics`. De **mapnaam is het commando**; hou `name:` gelijk aan de mapnaam.
- Namen zijn uniek over Team en Personal heen. Na het aanmaken `LinkSkills.cmd` draaien (in `G:\AUT_Claude\Skills`) zodat de skill in `%USERPROFILE%\.claude\skills` verschijnt.
- Bestand heet exact `SKILL.md`. Een ander `.md`-bestand ernaast wordt enkel gelezen als `SKILL.md` ernaar verwijst.

## Frontmatter

```markdown
---
name: <zelfde als mapnaam>
description: <waarover de skill gaat - wat erin zit, met de sleutelbegrippen>
when_to_use: <wanneer Claude hem moet openen - vragen, situaties, foutmeldingen>
---
```

- **`description` + `when_to_use` beslissen of de skill ooit geopend wordt** - bij het opstarten wordt enkel dit geladen, nooit de body. Samen max. **1536 tekens**, zonder afkapping.
- Zet er de woorden in die de gebruiker zal gebruiken (termen, codes, foutmeldingen, namen van POU's/bestanden). Geen vage taal als "diverse zaken".
- Formuleer **één scherpe trigger**. Lukt dat niet zonder "en ook wanneer ..." dan zijn het twee skills.
- Schrijf de description in dezelfde taal als de vragen van de gebruiker (hier: Nederlands).
- Bestaande Boschert-skills gebruiken één lange `description` zonder `when_to_use`; dat werkt ook, zolang de trigger er duidelijk in staat.

## Opbouw van de body

Volgorde die goed werkt (laat weg wat niet past):

1. **Titel + kernidee in enkele zinnen** - het principe dat alles verklaart.
2. **Het model / de feiten**: schema, tabellen, definities. Dit is de eigenlijke kennis.
3. **Hoe het werkt / hoe je het toepast**: stappen, regels, formules.
4. **Valkuilen** - wat verwarrend is, wat er niet uit de bron blijkt.
5. **Aandachtspunten / te verifiëren**: eerlijk wat niet onderzocht of niet zeker is.
6. **Waar zoeken bij een concrete vraag**: vraag → sectie of bestand/methode.
7. **Bronnen / geanalyseerd**: zie hieronder.

Stijl:
- **Korte, feitelijke zinnen; tabellen voor opsommingen** van assen, codes, parameters.
- Zeg **waarom**, niet enkel wat - een regel zonder reden wordt verkeerd toegepast in randgevallen.
- Concrete namen (assen, POU's, methodes, bestanden) letterlijk overnemen, in `code`-opmaak.
- Gebruik `[[andere-skill]]` om naar een verwante skill te verwijzen in plaats van hun inhoud te dupliceren.
- Onderscheid **zeker** (uit code/bron gelezen), **afgeleid** en **onbekend**; verzin niets. Label voorbeelden met verzonnen getallen als "illustratief".
- Schrijf voor de lezer die de vraag krijgt. Als het antwoord voor een machinebediener bedoeld is, zeg dat in de skill en beschrijf het gewenste antwoordformaat (wat, waarom, wat kan hij eraan doen).

## Bronnen en hergenereren

Onderaan elke skill die uit code of documenten is afgeleid, een kort blok:

- **Geanalyseerde methodes/bestanden/objecten** (exacte namen). Wijzigen die, dan moet de skill opnieuw bekeken worden - dat is de enige reden voor deze lijst.
- **Geen vermelding van aangeleverd materiaal** (tekening, tekstbestand, ...): de inhoud is in de skill opgenomen en de bron speelt verder geen rol. Alleen echte code-/projectbronnen die later kunnen wijzigen staan in de lijst hierboven.
- **Datum of projectversie** waarop het klopte, als de code kan veranderen.

## Groot of klein - splitsen

- Splits op **trigger**, niet op onderwerp. Een geladen skill blijft de hele sessie in context; elke `description` staat permanent in context.
- Hou `SKILL.md` onder ~500 regels. Wordt hij groter: het zelden gebruikte deel naar een apart bestand, en in `SKILL.md` een regel die zegt wanneer dat gelezen moet worden.
- Delen dezelfde trigger? Dan samen houden.
- Meerdere onderwerpen uit één opdracht (bv. een pijplijn met stappen A, B, C) worden meestal meerdere skills die naar elkaar verwijzen.

## Checklist voor je klaar bent

- [ ] Mapnaam volgt het patroon, `name:` is gelijk aan de mapnaam.
- [ ] `description` (+ `when_to_use`) noemt de termen en situaties waarop de skill moet triggeren; samen < 1536 tekens.
- [ ] Geen zin in de body waarvoor je een aangeleverd bestand moet openen om hem te begrijpen.
- [ ] Alle tekeningen/foto's/schema's staan uitgeschreven als tekst (+ evt. ASCII-schema).
- [ ] De bronbestanden staan niet in de skillmap en worden nergens in de tekst genoemd.
- [ ] Assen, richtingen, nulpunten, eenheden en kleurbetekenis staan expliciet.
- [ ] Onzeker of afgeleid is als zodanig gemarkeerd; tegenstrijdigheden in de bron zijn vermeld.
- [ ] Er is een "geanalyseerd"-blok met de exacte methodes/bestanden.
- [ ] Grote voorbeelden zitten in aparte bestanden met een duidelijke "lees dit wanneer ..."-regel.
- [ ] Elke structuur/variabele/POU waarnaar verwezen wordt is in de code nagekeken of verwijst naar een skill die haar uitlegt; wat niet nagekeken is staat als zodanig in de skill.
- [ ] Nakijkronde gedaan zonder de bron: niets dat nergens meer op slaat (legenda's, kleuren, labels), niets dat het antwoord niet raakt, niets dat ontbreekt.
- [ ] Onduidelijke of mogelijk waardevolle zaken en vermoede gaten zijn aan de gebruiker voorgelegd; er staan geen gokken in.
- [ ] `LinkSkills.cmd` gedraaid, skill verschijnt in de lijst.


