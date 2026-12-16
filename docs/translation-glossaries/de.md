# German (de) glossary — QuadStick Profile Studio

Register: **du** (lower case "du/dein" in running text, as German gaming UIs do).
Instructions in du-imperative ("Kopiere …", "Drück …", "Saug …"; the short
imperative without -e is fine for strong verbs: "Drück", "Zieh", "Steck").
Buttons/labels: infinitive or noun ("Speichern", "Abbrechen", "Schließen").
Quotes: „…“ in running text; '…' kept where the English uses '…' around names/values
(finding.json does that). Dash: " – " (en dash with spaces). Ellipsis: " …" with a
space before it in labels ("Datei importieren …", "Wird geladen …").
Numbers: decimal comma where we format; "%" with a space before it is standard in
German ("50 %"), but keep "{pct}%" placeholders as the English when the % is glued
to a placeholder (it is in tester `reached.*`); update `percent` uses "{percent} %".

| English | German | notes |
|---|---|---|
| sip (verb / noun) | saugen / Saugen | "a hard sip" = kräftiges Saugen; imperative "Saug …" |
| puff (verb / noun) | pusten / Pusten | "a soft puff" = sanftes Pusten |
| sips and puffs (inputs in general) | Saugen und Pusten | |
| soft / gentle | sanft | soft sip = sanftes Saugen; tester "gentle" = sanft too. Never "leicht"/"schwach". Where the English explains soft vs hard ("A soft one is gentle / a hard one is firm"): "mit wenig Druck" / "mit viel Druck" (device sipPuffHint, learn softDesc/hardDesc) |
| hard | kräftig | "long hard sip" = lang und kräftig saugen (checklist.json) |
| threshold | Schwelle | sip threshold = Saug-Schwelle |
| beep / click (feedback) | Piepton / Klicken | |
| Lip Button | Lippentaste | pressed with lip or chin |
| side tube | Seitenschlauch | (library.json, checklist.json) |
| mouthpiece | Mundstück | |
| tube (tester: left/centre/right tube) | Schlauch | linker / mittlerer / rechter Schlauch |
| hole (learn pages: left/centre/right hole) | Öffnung | linke / mittlere / rechte Öffnung |
| mode | Modus, pl. Modi | "Mode 3" = Modus 3 |
| profile | Profil | |
| row | Zeile | |
| mapping | Zuordnung | |
| output | Ausgabe | what the console sees |
| (output) function | Funktion / Ausgabefunktion | finding.json uses Ausgabefunktion |
| input | Eingabe | |
| toggle (function) | Umschalter / umschalten | |
| LED / light | LED (die LED, die LEDs) | learn "light" = LED or Lämpchen; status lights = Status-LEDs |
| purple / blue / red | lila / blau / rot | (led.json capitalises in its colour list) |
| flash drive | Flash-Speicher | (library, checklist, finding, learn, settings, editor). "Speicher" alone ONLY as a back-reference inside a message that already said "Flash-Speicher" (or in the emulation chip) |
| drive (as the computer shows it: plug in, choose, read, write, eject, back up, restore) | Laufwerk | "USB-Laufwerk", "QuadStick-Laufwerk"; eject = auswerfen. drive.json, device.profiles.*, checklist eject, error backup_*, desktop drive.* |
| firmware | Firmware | |
| emulation mode | Emulationsmodus | |
| joystick | Joystick | the QuadStick's mouth stick |
| left stick / right stick | linker Stick / rechter Stick | |
| stick click (L3/R3) | Stick-Klick | |
| D-pad | Steuerkreuz | (finding.json) |
| console | Konsole | |
| button names | Tastennamen | "{console}-Namen" |
| computer | Rechner | (library, checklist) |
| data cable | Datenkabel | |
| import / export | importieren / exportieren | |
| backup / back up | Sicherung / sichern | restore = wiederherstellen |
| tick / untick (checkbox) | anhaken / Haken entfernen | |
| reference card | Übersichtskarte | the summary sheet is a different printout: Kurzübersicht |
| preference / setting | Einstellung | |
| error / warning / info | Fehler / Warnung / Hinweis | |
| aim down sights | über Kimme und Korn zielen (Zielen) | |
| sprint | Sprint / sprinten | |
| Replace (OS copy dialog button) | Ersetzen | |
| library (Profiles page) | Profile / Profilübersicht | "Back to the library" = Zurück zu den Profilen |
| mode map (editor) | Moduskarte | learn.json `changingMode.wraps` and the editor tab (one word, no hyphen) |
| Tester tube names | tube.* are dative adjectives ("linken", "mittleren", "rechten") so "am {tube} Schlauch" works; input.where.* carry "am …" | tester.json |
| "drive" in a chip / short label | Speicher (not "Laufwerk": on a console that reads as the disc drive) | library emulationChip.noDrive |
| wireless | kabellos | |
| What's new | Neuigkeiten / „Neu in {version}“ | update.json |
| hold / toggle / repeat / pulse / tap / delay (function names in prose) | halten / umschalten / wiederholen / Impuls / antippen / verzögern | keywords themselves stay English |
| Rows (editor tab) | Zeilen | editor.tabs.table; pad "der Tab „Zeilen“" |
| How it behaves (function column/picker) | Verhalten | rows.table.colFunction, functionPicker.label |
| sequence (inputs in order) | Abfolge | (finding.json) |
| note (private, per row) | Notiz | "Note to yourself" = Notiz für dich |
| Undo my changes | Änderungen verwerfen | editor + settings bottom bar |
| unused row (no input) | Zeile ohne Eingabe | not "die nichts auslöst" (wrong direction) |
| mapping sentence | "Bei {input} wird {output} gedrückt." / pad "Gedrückt bei {input}" | input names are nouns, so "bei" keeps the case neutral |
| PS5 buttons | Dreieck / Kreis / Quadrat / Kreuz; Erstellen, Optionen, PS-Taste, Touchpad | Sony DE |
| Xbox buttons | Ansicht, Menü, Teilen, Xbox-Taste | Microsoft DE (Ansichtstaste/Menütaste shortened) |
| switch inputs / switch jacks | Schaltereingänge / Schalterbuchsen | top/bottom jack = obere/untere Buchse, lip jack = Lippen-Buchse |
| status LEDs / "lights" that pick a file | Status-LEDs / LEDs | |
| "{from}" default source (settings) | "Vorgabe: {from}"; {from} = "Einstellungen des QuadStick" / "Werkseinstellung des QuadStick" / "QuadStick" | article-less nominative so it fits after "Vorgabe:" everywhere: leaveItTo "Vorgabe: {from}", notSetHere "Hier nicht gesetzt – Vorgabe: {from}.", blankDecidedBy "Leere Felder übernehmen die Vorgabe: {from}." (settled) |
| pressure levels (device table) | Druckstufen | Sanftes Pusten / Pusten / Saugen / Sanftes Saugen |
| emulation (setting label) | "Welchen Controller er nachahmt" | pretend-controller mode = Emulationsmodus |
| mapping (in general prose too) | Zuordnung(en) | not "Belegung" (checklist gameDetail aligned) |
| validation errors | Fehler aus der Prüfung | editor export.refusedByApi = error export_refused / convert_refused |
| starter profile (template) | Startprofil | error not_a_template |
| upload (noun) | Upload / hochgeladene Datei | error.json |
| Cross-origin request | Cross-Origin-Anfrage | error csrf_cross_origin |
| test modes (tester testMode.*) | Joystick / Kräftiges Saugen & Pusten / Sanftes Saugen & Pusten / Kombinationen / Alles | |
| macOS Applications folder | Ordner „Programme“ | desktop update.readyMac |
| macOS menu | Über, Dienste, Darstellung, Bearbeiten, Ausblenden, Andere ausblenden, Alle einblenden, Beenden, Vollbildmodus aktivieren, Ausschneiden, Kopieren, Einsetzen, Alles auswählen | desktop webview.cocoa.menu.* |
| disk (full) / disk space | Datenträger / Speicherplatz | desktop update.* |
| input label (core catalog) | "Saugen ({tube})", "Sanftes Pusten ({tube})" – noun first, hole in brackets, so "Bei Saugen (Links) wird …" reads; tube words Links / Mitte / Rechts / Links + Mitte / Alle drei / Seitenschlauch | core/qsprofile/locales/de.json |
| joystick direction (input) | Joystick oben / unten / links / rechts; compass N, NO, O, SO, S, SW, W, NW; inner ring = "(innen)"; "Joystick centred" = Joystick in Ruhe | core catalog |
| stick output | Linker Stick nach oben …; D-pad output = Steuerkreuz N / NO … | core catalog |
| DS4 Share / Options (outputs select/start) | Teilen / Optionen (follows pad.json) | core catalog |
| dead zone / deflection | Totzone / Ausschlag; multiplier = Faktor | core pref labels |
| relay | Relais 1 an / aus / umschalten | core catalog |
| auto-fire (card badge) | Dauerfeuer; delay_off badge = Nachlauf; hold to latch = einrasten | card.fnWord |
| sequence "A then B" | "{first} dann {next}"; thenNote quotes „dann“ | card |
| LED colour letters (card dots) | L (Lila), B (Blau), R (Rot) | card.led.letter |
| reference card / summary / control table titles | QuadStick-Übersicht / QuadStick-Kurzübersicht / QuadStick-Steuerungstabelle | card.* |
