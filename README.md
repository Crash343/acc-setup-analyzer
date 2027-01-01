<p align="center">
  <img src="accanalyzer/assets/icon.png" width="96" alt="ACC Setup-Analyzer">
</p>

<h1 align="center">ACC Setup-Analyzer</h1>

<p align="center">
  Wertet deine MoTeC-Telemetrie aus <b>Assetto Corsa Competizione</b> aus und schreibt dir ein angepasstes Setup –
  getrennt für <b>Rennen</b> und <b>Quali</b>. Ausgelegt für <b>GT3-Fahrzeuge</b>.
</p>

<p align="center">
  <a href="https://github.com/Crash343/acc-setup-analyzer/releases/latest"><img src="https://img.shields.io/github/v/release/Crash343/acc-setup-analyzer?label=Download&color=d62027" alt="Download"></a>
  <a href="https://github.com/Crash343/acc-setup-analyzer/actions/workflows/build-exe.yml"><img src="https://github.com/Crash343/acc-setup-analyzer/actions/workflows/build-exe.yml/badge.svg" alt="Build"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4" alt="Windows">
  <a href="LICENSE"><img src="https://img.shields.io/badge/Lizenz-GPL--3.0-555" alt="Lizenz GPL-3.0"></a>
</p>

<p align="center">
  <img src="docs/reifendruck.png" width="820" alt="Reifendruck-Empfehlung je Rad für Rennen und Quali">
</p>

---

## Was das Tool kann

- **Erkennt Sessions und Runden automatisch.** Eine Aufnahme mit z. B. 3× Quali + 3× Rennen wird sauber getrennt.
  Jede Runde bekommt einen Typ (Start, Outlap, gezeitet, Box/Stopp, Inlap). Nur saubere Runden fließen in die Werte ein.
- **Rennen und Quali getrennt auswerten.** Jede Session ist als Rennen, Quali oder „nicht auswerten“ einstellbar.
  Einzelne Runden oder ganze Stints lassen sich in der Rundenansicht streichen. Sie zählen dann in keiner Berechnung.
- **Sprit am Session-Ende.** Zeigt, wie viel Liter übrig waren und für wie viele Runden bzw. Minuten das noch gereicht hätte.
- **Verkehr von hinten.** Ton und Sprachansage, sobald ein schnelleres Auto auf 3 Sekunden herangefahren ist (einstellbar).
- **Reifendruck pro Rad.** Die Draufsicht aufs Auto zeigt, welches Rad wie viele Clicks rauf oder runter braucht.
- **Unter-/Übersteuern je Kurve.** Für jede Kurve getrennt nach Eingang, Mitte und Ausgang. Zeigt sich ein Muster über mehrere Kurven
  (z. B. nur in schnellen Kurven), gibt es das passende Setup-Paket dazu.
- **ABS und TC je Kurve.** Wie lange ABS (Bremszone) und TC (Ausgang) je Runde regeln, wo ein Rad trotz ABS blockiert
  und wo die Hinterräder durchdrehen. Betrifft es mehrere Kurven, gibt es das Setup-Paket dazu.
- **Ton bei blockierenden oder durchdrehenden Rädern.** Live, mit eigenem Klang. Normales kurzes ABS-/TC-Regeln piept bewusst nicht.
- **Live-Auswertung ohne MoTeC-File.** Schon während der Session, nach jeder Runde: ideal, um auf einer neuen Strecke mit dem
  Aggressive-Preset ein Setup zu erarbeiten.
- **Vergleich mit einer Referenzrunde.** Deine Runde gegen die Hotlap z. B. eines Esport-Fahrers:
  Zeitverlust je Kurve mit Begründung (Bremspunkt, Kurvenminimum, Vollgas, Lenkeinschlag), Diagramme und Setup-Unterschiede.
- **Weitere Empfehlungen.** Bremsbalance, Traktion, Fahrwerk/Bumpstops, Bremsbelüftung und Rundenzeit-Verluste.
- **Fertige Setup-Dateien.** Je Auswertung entsteht eine neue ACC-Setup-Datei, Name z. B. `20C_24C_39F.json` (Luft °C, Asphalt °C, Liter).
  Dein Original bleibt unverändert.
    - **Rennen**: Sprit für die Renndauer.
    - **Quali voll**: Sprit für die ganze Quali.
    - **Quali kurz**: Outlap, 3 schnelle Runden, Inlap.
- **Live-Mitschnitt während der Fahrt.** Luft- und Asphalttemperatur, Session-Art, Session-Dauer und Spritverbrauch kommen direkt aus ACC.
  Diese Werte stehen nicht im MoTeC-Export. **Geschätzt wird nichts.**
- **Ausführlicher HTML-Report** mit Tabellen und Diagrammen.

## Download & Start

1. **[ACC-Analyzer.exe herunterladen](https://github.com/Crash343/acc-setup-analyzer/releases/latest)**.
   Es ist eine einzelne Datei, eine Installation ist nicht nötig.
2. Doppelklick, und das Programmfenster öffnet sich.

> **Windows SmartScreen** meldet beim ersten Start evtl. „Der Computer wurde geschützt“. Klick dann auf *Weitere Informationen* → *Trotzdem ausführen*.
> Die .exe ist nicht signiert, und manche Virenscanner stufen solche Programme fälschlich als verdächtig ein.
> Der erste Start dauert ein paar Sekunden, weil die Datei sich selbst entpackt.

### Telemetrie in ACC einschalten (einmalig)
Stell im Setup unter **Electronics → Telemetry Laps** die Anzahl Runden ein, z. B. 99. ACC legt die Aufnahmen dann unter
`Dokumente\Assetto Corsa Competizione\MoTeC` ab (`.ld` + `.ldx`).

## Aufbau des Fensters

Die Reiter sind nach dem Ablauf geordnet:

| Reiter | Wann | Inhalt |
|---|---|---|
| 🏁 **Renn-Anzeige** | während der Fahrt | große, farbige Live-Werte; auf Knopfdruck als eigenes Fenster (z. B. zweiter Bildschirm) |
| 🔴 **Live-Setup** | in der Box | Live-Auswertung der laufenden Session, Setup speichern, Zähler „Während der Fahrt“ |
| ⛽ **Rennrechner** | vor dem Rennen | Sprit fürs Rennen, Sprit-Datenbank |
| 📂 **MoTeC-Auswertung** | nach der Fahrt | Aufnahme laden, Sessions, Bedingungen; Unterreiter Übersicht / Rennen / Quali / Runden |
| ⚖ **Vergleich** | nach der Fahrt | deine Runde gegen eine Referenzrunde |
| ⚙ **Einstellungen** | selten | Live-Mitschnitt, Fokus-Wächter, Telemetrie 99, alle Töne und Ansagen mit Testknöpfen |

Oben rechts zeigt ein farbiges Feld den Live-Status (grün = ACC wird gelesen). Das Programm merkt sich den zuletzt
benutzten Reiter.

**Dunkelmodus:** Unter **⚙ Einstellungen → Darstellung** zwischen *☀ Hell* und *🌙 Dunkel* wählen. Die Umstellung gilt
sofort für alle Reiter (auch Diagramme und Tabellen) und wird gemerkt. Die Renn-Anzeige ist immer dunkel.

## MoTeC-Auswertung: so benutzt du es

1. **Aufnahme wählen:** Im Reiter **📂 MoTeC-Auswertung** ist die neueste `.ld` aus dem MoTeC-Ordner schon vorausgewählt. Klick auf **Laden**.
2. **Gefahrenes Setup wählen** (optional, aber empfohlen): die `.json` aus `Dokumente\Assetto Corsa Competizione\Setups\<Auto>\<Strecke>`.
3. **Sessions prüfen:** Jede erkannte Session hat ein Auswahlfeld *Rennen / Quali / nicht auswerten*. Bei Bedarf ändern, dann **Neu auswerten**.
4. **Bedingungen prüfen:** Luft, Asphalt und Dauer je Rennen und Quali sowie die Anzahl schneller Quali-Runden.
   Mit Live-Mitschnitt sind die Felder ausgefüllt, sonst leer. Du kannst sie selbst eintragen, dann **Übernehmen**.
5. **Unterreiter 🏁 Rennen / ⏱ Quali:** Hier stehen die Auto-Grafik, die Empfehlungen und die Setup-Änderungen. Jede Änderung lässt sich abwählen.
   Danach je Variante **… speichern**. Vorgeschlagen wird der Ordner deines Setups, so taucht die Datei in ACC direkt in der Setup-Liste auf.
6. **Weitere Unterreiter:** **Übersicht** vergleicht Rennen und Quali. **Runden** listet jede Runde mit Typ, Zeit, Druck und Temperatur.
   *🌐 Report im Browser* zeigt den HTML-Report, er liegt in `Dokumente\ACC-Analyse`.
   - **Runden streichen:** Im Unterreiter **Runden** eine oder mehrere Runden markieren (Strg/Shift + Klick) und **✂ Runden streichen** klicken,
     oder doppelklicken. Gestrichene Runden zählen weder beim Druck-Ø noch bei Temperaturen, Balance oder Bestzeit.
     Ein gestrichener Stint wird dabei nicht geteilt, die Runde danach zählt also weiter mit.
     **✂ ganzen Stint streichen** nimmt alle Runden von der letzten Start-, Out- oder Boxenrunde bis vor die nächste.
     Das Tool merkt sich die Auswahl je Aufnahme in `Dokumente\ACC-Analyse\gestrichene_runden.json`.
   - **Sprit am Session-Ende** steht in den Unterreitern 🏁 Rennen / ⏱ Quali und im Report. Der MoTeC-Export hat keinen Sprit-Kanal.
     Es werden nur gemessene Werte gezeigt: Start- und Restmenge gibt es nur, wenn der Analyzer beim Fahren offen war.
     Ohne Messung steht dort „keine Messung“ – geschätzt oder aus dem Setup übernommen wird nichts.
     Dazu eine Vergleichszeile: wie viele Liter für genau diese Runden + 1 Runde Reserve gereicht hätten (weniger/mehr tanken).
7. **Mehr Platz:** *Sessions & Bedingungen ausblenden* (rechts im Kasten *Aufnahme*) klappt die beiden Kästen ein,
   dann haben die Ergebnisse die ganze Höhe.

**Drag & Drop:** Du kannst eine `.ld` (und optional die Setup-`.json`) auf `ACC-Analyzer.exe` ziehen. Das Fenster öffnet sich dann mit diesen Dateien.

## Live-Mitschnitt: Fenster beim Fahren offen lassen

Der MoTeC-Export enthält **keine** Luft- und Asphalttemperatur, keine Session-Art und -Länge und keinen Sprit.
Deshalb liest das Fenster diese Werte alle 5 Sekunden aus dem Speicher von ACC (Shared Memory), solange es offen ist.
Unten rechts steht dann z. B. *● Live: Quali, noch 12 min · Luft 19 °C · Asphalt 26 °C*.

- Gespeichert wird nach `Dokumente\ACC-Analyse\live\live_<Datum>.jsonl`.
- Beim Auswerten ordnet das Tool die Werte über die Uhrzeit den Sessions der Aufnahme zu.
  Damit gelten die Session-Art aus ACC, die echte Session-Dauer und der **gemessene** Verbrauch pro Runde.
- Das Fenster darf schon vor ACC offen sein. Es liest nur und verändert nichts an ACC.
- **Ohne Mitschnitt wird nichts geschätzt.** Die Felder bleiben dann leer, bis du die Werte selbst einträgst.
  Bis dahin bleibt der Sprit für *Rennen* und *Quali voll* unverändert. Die Datei heißt dann `<Original>_rennen.json` usw. statt `20C_24C_39F.json`.

## Live-Auswertung: Setup erarbeiten, bevor das MoTeC-File da ist

Solange der Live-Mitschnitt läuft, puffert das Fenster die aktuelle Session mit ca. 25 Werten pro Sekunde. Ab der 2. abgeschlossenen
Runde wertet der Reiter **🔴 Live-Setup** nach jeder Runde automatisch aus: Druck pro Rad, Temperaturen, Unter-/Übersteuern je Kurve und Setup-Vorschläge.

**Neue Strecke, noch kein Setup:**

1. In ACC das Preset **Aggressive** laden und 3–5 saubere Runden am Stück fahren.
2. Im Reiter **🔴 Live-Setup** die Empfehlungen ansehen. Die 1. Runde nach der Box zählt beim Druck nicht, weil die Reifen da noch kalt sind.
3. Das Preset in ACC im Setup-Menü unter eigenem Namen speichern. Im Reiter **🔴 Live-Setup** dann *Neuestes Setup verwenden* klicken
   (nimmt die zuletzt gespeicherte Datei im Ordner von Auto und Strecke) oder *Setup-Datei wählen*.
   Dann das angepasste Setup speichern (Name wie gewohnt `Luft_Asphalt_Liter`), in ACC laden und weiterfahren.

- **Töne beim Fahren:** Während du fährst, piept es bei Unter- oder Übersteuern. Ein tiefer Ton bedeutet Untersteuern, ein hoher Übersteuern.
  Je stärker das Auto unter- oder übersteuert, desto schneller folgen die Töne, ähnlich wie bei einer Einparkhilfe.
  Im Reiter **🔴 Live-Setup** stehen im Kasten *Während der Fahrt* Zähler wie bei ACC Race Engineer:
  langsam/schnell (Grenze 100 km/h) × Bremsen/Rollen/Gas. Die Schwellen in Grad Schräglauf (vorne − hinten) stellst du
  im Reiter **⚙ Einstellungen** ein; dort lassen sich die Töne auch testen und abschalten.
  Die Einstellungen werden in `Dokumente\ACC-Analyse\einstellungen.json` gespeichert.
- **Verkehr von hinten:** Kommt ein schnelleres Auto auf 3 Sekunden heran, piept es dreimal steigend und eine Stimme sagt
  „Achtung, schnelleres Auto hinter dir“. Der Abstand, Ton und Sprachansage sind im Reiter **⚙ Einstellungen** einstellbar.
  Gemeldet wird erst, wenn das Auto vorher weiter weg war und aufholt.
  Im **Rennen** bleibt es in den ersten Runden still (Standard 3, einstellbar unter *Im Rennen die ersten … Runden keine
  Meldung*, 0 = immer melden). Im Startgetümmel überholen sich alle ständig. Wer am Ende dieser Runden schon dicht
  hinter dir ist, wird erst gemeldet, wenn er einmal zurückgefallen ist und wieder herankommt.
  Training und Quali sind davon nicht betroffen.
  So funktioniert es: ACC liefert nur die Koordinaten der anderen Autos. Das Tool merkt sich aus deiner eigenen Fahrt, wann du wo warst.
  Der Abstand ist die Zeit, seit du an der Stelle warst, an der der Gegner jetzt ist. Deshalb braucht es zuerst **eine volle Runde**,
  um die Strecke zu lernen.
- **Räder blockieren / drehen durch:** eigener Ton, nur bei echten Ausreißern.
    - *Blockieren* (zwei tiefe Brummtöne): ein Rad dreht beim Bremsen mehr als 25 % langsamer als das Auto fährt, trotz ABS.
      Drehen alle vier Räder zu langsam, rutscht das Auto seitlich – das zählt nicht.
    - *Wheelspin* (drei schnelle hohe Töne): ein Hinterrad dreht beim Gasgeben mehr als 20 % schneller.
    - *TC länger als … s* (ein langer Ton, Standard 1 s): die Traktionskontrolle regelt ohne Pause. *ABS länger als … s* ist
      standardmäßig aus, weil das ABS bei GT3 in vielen Bremszonen lange regelt.
    - Den Radumfang lernt das Tool in den ersten Sekunden auf einer Geraden. Alles ist einzeln abschaltbar und testbar.
- **Fokus-Wächter** (Reiter **⚙ Einstellungen**, standardmäßig an): Nimmt ein anderes Fenster ACC während der Fahrt den Fokus,
  holt das Tool ACC sofort wieder nach vorne (nach etwa einer halben Sekunde). Es greift nur ein, wenn du schneller als
  20 km/h fährst und nicht in der Boxengasse bist. In der Box, im Pausenmenü oder bei stehendem Auto kannst du also frei in
  andere Programme wechseln. Welches Programm den Fokus genommen hat, steht im Reiter **🔴 Live-Setup** und in
  `Dokumente\ACC-Analyse\fokus_log.txt`. So lässt sich der Verursacher finden.
- **Platz auf kleineren Bildschirmen:** Das Fenster passt sich dem Bildschirm an. Die Knöpfe zum Speichern des Setups
  stehen immer sichtbar unten, nur die Liste der Änderungen darüber rollt.
- Ausgewertet wird als *Rennen* (Stint-Logik) oder in einer Quali-Session als *Quali*. Oben im Reiter lässt sich das umstellen.
- Live liefert ACC zusätzlich den **Schräglaufwinkel jedes Rads**. Damit ist die Unter-/Übersteuern-Erkennung genauer als aus dem MoTeC-File.
- Die Daten bleiben nur im Speicher. Eine neue Session (oder ein Neustart) beginnt von vorn. Der Report landet als `Live_<Strecke>_<Auto>_<Zeit>_report.html` in `Dokumente\ACC-Analyse`.

## Renn-Anzeige: groß und farbig während der Fahrt

Der Reiter **🏁 Renn-Anzeige** zeigt die wichtigsten Live-Werte groß an. Hier gibt es nichts zu bedienen, und die Schrift wächst mit dem Fenster.

**Eigenes Fenster (zweiter Bildschirm):** Rechts oben auf **🗗 Eigenes Fenster** klicken, das Fenster auf den zweiten
Bildschirm ziehen und groß machen; **F11** schaltet Vollbild ein und aus. Position, Größe und Vollbild merkt sich das
Programm. Das Fenster geht **nur** auf deinen Klick auf, nie von selbst während der Fahrt – ein neu aufgehendes Fenster
könnte ACC sonst den Fokus nehmen. Also vor dem Fahren öffnen.

- **Oben:** Position, Runde, aktuelle, letzte und beste Rundenzeit, Restzeit.
- **Reifen je Rad:** Die Kachelfarbe zeigt die Kerntemperatur, darunter stehen Druck und Bremse als farbige Felder.
  Blau heißt zu kalt bzw. zu niedrig, Hellblau knapp darunter, Grün im Zielfenster, Orange knapp darüber, Rot deutlich darüber.
  Zielfenster (Trockenreifen, wie in der Auswertung): Druck heiß 26,0–27,0 psi, Kern 75–95 °C, Bremse 350–750 °C.
  Bei der Bremse zählt die Spitze der letzten 20 Sekunden, weil sie auf jeder Geraden abkühlt.
  *Ø Rd* ist der Durchschnitt der letzten vollen Runde (nur in Fahrt, ohne Boxengasse).
  Mit Regenreifen bleibt alles grau: Für sie gibt es keine verlässlichen Zielwerte.
- **Sprit:** Liter im Tank, Verbrauch je Runde und Reichweite. Im Rennen siehst du außerdem, ob der Sprit bis ins Ziel reicht.
  Das Ziel ist die erste Überfahrt der Linie nach Ablauf der Zeit.
  Alles kommt aus dem **gemessenen** Verbrauch dieser Session (ab der 2. sauberen Runde). Vorher steht hier nichts.
- **Rechts:** Abstand zum Auto hinter dir (blinkt rot bei der Meldung), Unter-/Übersteuern, TC und ABS leuchten, wenn sie regeln.

## Rennrechner (Sprit)

Im Reiter **⛽ Rennrechner** die Renndauer in Minuten eintragen. Das Tool rechnet die Liter Sprit aus, die du tanken musst.

- **Rundenzeit** und **Verbrauch** werden automatisch eingetragen: aus der Live-Auswertung, sonst aus der geladenen Aufnahme.
  Ohne gemessenen Verbrauch nimmt das Tool die Schätzung von ACC aus dem gewählten Setup. Beide Werte lassen sich überschreiben.
  *Werte aus Aufnahme/Live übernehmen* setzt sie wieder zurück.
- **Rechnung:** Runden = volle Runden in der Renndauer + 1. Die Runde, in der die Zeit abläuft, wird zu Ende gefahren.
  Dazu kommen die Formationsrunde (abwählbar) und die Reserve (Standard 1 Runde). Die Summe wird mit dem Verbrauch multipliziert
  und auf ganze Liter aufgerundet.
- **Sprit-Datenbank (rechts):** *Wagen* und *Strecke* wählen, das Tool übernimmt Verbrauch und Ø Rundenzeit aus deinen
  bisherigen Fahrten (Median aller Messungen). Dann nur noch die Renndauer eintragen.
  - Gemessen wird **während der Fahrt**, solange der *Live-Mitschnitt* an ist (⚙ Einstellungen). Eine Auswertung ist dafür nicht nötig.
    Das Tool liest den Sprit beim Überfahren der Ziellinie. Ab 2 sauberen Runden steht die Session in der Datenbank
    und wird nach jeder weiteren Runde aktualisiert (eine Messung je Session). Oben rechts im Live-Status steht
    *Sprit: n Runden gemessen*.
  - Runden mit Box/Boxengasse, Nachtanken oder Pause zählen nicht. Die erste Runde bis zur Ziellinie zählt auch nicht.
    Es gibt nur echte Messwerte, keine Schätzungen.
  - Ausreißer (z. B. eine Session mit Safety Car) in der Liste markieren und *Messung löschen*.
  - Datei: `Dokumente\ACC-Analyse\sprit_datenbank.json`.

## Vergleich mit einer Referenzrunde

Wo verlierst du gegenüber einer schnelleren Runde Zeit, und warum?

1. Eine Referenz-Aufnahme (`.ld`, die `.ldx` ist optional; auch der Export einer einzelnen Runde geht) für **dasselbe Auto und dieselbe Strecke** in `Dokumente\ACC-Analyse\Referenz` legen.
   Unterordner sind erlaubt. Eine Setup-`.json` mit gleichem Namen (oder als einzige im Ordner) wird mitverglichen.
   Der Knopf *Referenz-Ordner öffnen* legt den Ordner an.
2. Deine eigene Aufnahme wie gewohnt laden.
3. Im Reiter **⚖ Vergleich** die Referenz wählen. Verglichen wird jeweils die schnellste gültige Runde. Beide Runden lassen sich umstellen.

- **Wo du verlierst:** Δ-Zeit über die Runde und Zeitverlust je Kurve (Kurve mit Bremszone bis zur nächsten Kurve).
  Die drei größten Verluste stehen oben mit Begründung, z. B. *K7: +0,32 s, bremst 18 m früher, Kurvenminimum 6 km/h langsamer*.
- **Tabelle:** Bremspunkt, Kurvenminimum und Vollgas-Punkt, jeweils deins / Referenz. Ein Klick auf eine Kurve zoomt die Diagramme dorthin.
- **Diagramme:** Δ-Zeit, Geschwindigkeit, Gas, Bremse und Lenkung über die Strecke, mit Zoom und Verschieben.
- **Streckenkarte:** rechts neben den Diagrammen. Die drei Abschnitte mit dem größten Zeitverlust sind rot, orange und gelb eingefärbt.
  Ein Klick auf die Karte zeigt die Kurve in Tabelle und Diagrammen. Der Knopf *🗺 Karte groß* öffnet sie in einem eigenen Fenster (mit Zoom). Die Form wird aus Gierrate und Tempo berechnet,
  weil das MoTeC-File keine GPS-Daten enthält. Sie ist deshalb nicht maßstabsgetreu, aber gut wiedererkennbar.
- **Setup:** Liegt eine Referenz-Setup-Datei bei und hast du dein Setup gewählt, erscheinen alle unterschiedlichen Werte (Clicks).

Referenz-Dateien von Coaching-Seiten (Coach Dave, VRS, Track Titan …) bitte nur für dich verwenden und nicht weitergeben.
Viele stehen unter Nutzungsbedingungen. Das Tool lädt nichts selbst herunter.

## Die Setup-Dateien

| Variante | Sprit | Beispiel |
|---|---|---|
| 🏁 **Rennen** | Renndauer ÷ Ø-Rundenzeit (aufgerundet) + Formationsrunde + 1 Runde Reserve | `20C_24C_39F.json` |
| ⏱ **Quali voll** | Quali-Dauer ÷ Ø-Rundenzeit (aufgerundet) + Inlap + 1 Runde Reserve | `21C_25C_33F.json` |
| ⚡ **Quali kurz** | Outlap + 3 schnelle Runden + Inlap + 1 Runde Reserve | `21C_25C_20F.json` |

- **Druck und Fahrwerk** sind in beiden Quali-Varianten gleich, nur der Sprit unterscheidet sich.
- **Verbrauch pro Runde:** gemessen im Live-Mitschnitt, sonst `fuelPerLap` aus deinem Setup. Diesen Wert schreibt ACC selbst ins Setup, er ist eher vorsichtig.
- **Was geändert wird** (weitere Befunde werden nur aufgelistet, damit du nicht alles auf einmal änderst):
    - Reifendruck, Sturz und Bremsbelüftung, jeweils datengetrieben.
    - Die Click-Änderungen der **zwei wichtigsten Befunde**, z. B. Bremsbalance, Stabi, Federn, Diff-Preload, Heckflügel oder ABS.
- **Format:** Die Datei hat exakt das ACC-Format des Originals (Tabs, Zeilenenden, Zahlenformat). Ein Vergleich zeigt nur die geänderten Zeilen.
- **Setup für andere Temperaturen:** Lädst du z. B. `30C_38C_…` und fährst bei 20 °C, weist der Report darauf hin. Die Druck-Empfehlung beruht auf den
  gemessenen Drücken und gleicht das aus. Die neue Datei bekommt die echten Temperaturen im Namen.
- **Telemetrie 99 in allen Setups:** ACC schreibt nur dann ein MoTeC-File, wenn im Setup unter Elektronik die
  *Telemetrie-Runden* über 0 stehen. Ist unten im Fenster **„Telemetrie 99 in allen Setups (beim Start)“** an, setzt das Tool
  bei jedem Start in allen Setups unter `Dokumente\Assetto Corsa Competizione\Setups` den Wert auf 99. Beim Einschalten passiert
  das sofort einmal.
    - Geändert wird nur diese eine Zahl. Format, alle anderen Werte und das Änderungsdatum der Datei bleiben gleich.
    - Die fest eingebauten ACC-Presets (Aggressive/Safe) sind keine Dateien und lassen sich nicht ändern. Sobald du ein
      Preset in ACC unter eigenem Namen speicherst, wird es beim nächsten Start mit erfasst.
    - Läuft ACC schon, übernimmt es den neuen Wert erst, wenn du das Setup neu lädst.
    - Die Einstellung steht in `Dokumente\ACC-Analyse\einstellungen.json`, neben der Sprit-Datenbank.

## Der Report

<p align="center">
  <img src="docs/report.png" width="760" alt="Report: Sessions und Vergleich Rennen/Quali">
</p>

<details>
<summary><b>Diagramme im Report</b> (Rundenzeiten je Session, beste Runde, Druck, Reifen- und Bremsentemperatur je Runde)</summary>
<p align="center"><img src="docs/diagramme.png" width="900" alt="Diagramme"></p>
</details>

## Wie ausgewertet wird

<details>
<summary><b>Sessions und Runden</b></summary>

- Eine `.ld` enthält oft mehrere Sessions. Getrennt wird an **Stillständen über 2 Minuten**. Kürzere Stillstände, etwa ein Boxenstopp
  oder Return-to-Pit in der Quali, bleiben in der Session.
- Mit Live-Mitschnitt kommt die Session-Art direkt aus ACC. Ohne gilt eine Session als **Rennen**, wenn sie mit einem Start vom Grid
  oder einer langsamen Formationsrunde beginnt.
- Rundengrenzen kommen aus den Beacons der `.ldx`, ergänzt um den `TIME`-Kanal.
- Als **gültig** zählt eine gezeitete Runde, wenn ihre Länge der normalen Rundenlänge entspricht und die Zeit höchstens 20 % über der besten liegt.
</details>

<details>
<summary><b>Rennen und Quali</b></summary>

- **Rennen:** Standard sind Rennen und Longruns (≥ 6 gültige Runden). Die 1. Runde jedes Stints zählt nicht zum Ø-Druck, weil die Reifen da noch kalt sind.
- **Quali:** alle übrigen Sessions mit gültiger Runde. Hier zählen alle gezeiteten Runden, weil die Outlap die Reifen schon anwärmt.
- **Ausreißer:** Ab 3 Sessions in einer Auswertung zählt eine Session nicht zum Ø, wenn ihr Ø-Druck mehr als 1 psi vom Median abweicht.
  Typische Ursache: andere Kaltdrücke. Der Report nennt die Session.
- **Toleranz:** Druckabweichungen bis ±0,1 psi gelten als „passt“. 1 Click = 0,1 psi.
</details>

<details>
<summary><b>Unter-/Übersteuern je Kurve</b></summary>

- **Kurven:** Streckenstücke, in denen die mittlere Querbeschleunigung über die gültigen Runden über 0,7 g liegt, plus die Bremszone davor.
  Sie werden ab Start/Ziel als K1, K2 … nummeriert (nicht die offiziellen Kurvennummern). Dazu kommen Position in % der Runde und langsamste Stelle.
- **Phasen:** Eingang (auf der Bremse), Mitte (weder Gas noch Bremse), Ausgang (am Gas nach dem Scheitel).
- **Messgrößen:**
    - Live: Schräglauf vorne minus hinten. Vorne mehr bedeutet Untersteuern.
    - Aus MoTeC: Lenkreaktion (Gierrate pro Lenkwinkel) im Vergleich zur Fahrt mit wenig Querbeschleunigung, dazu Gegenlenken.
- **Setup-Vorschlag** nur bei einem Muster:
    - Untersteuern oder Übersteuern in mindestens der Hälfte der schnellen Kurven (≥ 170 km/h) führt zum Aero-Paket (Heckflügel/Fahrhöhe).
    - Dieselbe Phase in mindestens 40 % der langsamen und mittleren Kurven führt zum mechanischen Paket (Bremsbalance, Stabi, Federn, Preload).
- **Spalte ABS / TC:** Sekunden je Runde, in denen das ABS in der Bremszone bzw. die TC am Ausgang regelt.
    - *stark* = ABS in mehr als 70 % der Bremszone bzw. TC in mehr als 50 % des Ausgangs.
    - *blockiert v./h.* = Rad der Achse mehr als 25 % langsamer als das Auto in mehr als 5 % der Bremszone (nur eine Achse).
    - *Wheelspin* = Hinterrad mehr als 20 % schneller in mehr als 5 % des Ausgangs.
    - Setup-Paket ab 3 Kurven mit Blockieren vorne / ABS stark (Bremsbalance), 2 Kurven Blockieren hinten,
      3 Kurven TC stark / Wheelspin (Traktion).
</details>

## Grenzen

- **Nur GT3:** Zielwerte (Heißdruck 26,8 psi, Reifen- und Bremsentemperaturfenster) und Click-Richtungen sind auf ACC-GT3 abgestimmt.
  Mit GT4, GT2, Cup- oder Challenge-Autos sind die Empfehlungen nicht verlässlich.
- **ABS / TC / Radschlupf – was belegt ist und was nicht:**
    - *Belegt:* Rennreifen haben die meiste Brems- bzw. Antriebskraft bei ca. 5–15 % Schlupf, danach fällt der Grip ab
      ([theRACINGLINE](https://theracingline.net/2018/race-car-tech/race-tech-explained/tyres-longitudinal-forces/),
      [Wikipedia: Slip ratio](https://en.wikipedia.org/wiki/Slip_ratio)). Die Grenzen *Blockieren* (25 %) und *Wheelspin* (20 %)
      liegen deshalb bewusst klar darüber: Dort rutscht der Reifen wirklich, normales Regeln am Limit zählt nicht.
    - *Belegt (qualitativ):* Viel ABS verlängert in ACC den Bremsweg, eine zu hohe TC macht den Ausgang langsamer.
    - *Annahmen ohne Quelle:* „stark“ (ABS > 70 % der Bremszone, TC > 50 % des Ausgangs), die Ton-Grenzen TC 1 s / ABS 1,5 s
      und „Setup-Paket ab 3 Kurven“. Für ACC oder echte GT3 gibt es keine veröffentlichten Werte, wie viel Regeln normal ist.
      „ABS 1.2 s“ ohne „stark“ ist kein Fehler, sondern zeigt nur, wo die Systeme arbeiten.
- **Schwellwerte sind Annahmen.** Druckfenster, Temperaturen und Balance-Schwellen sind an echten Sessions plausibilisiert,
  aber nicht gegen ein „perfektes“ Setup kalibriert. Teste pro Fahrt nur 1–2 Änderungen.
- **Reifentemperatur:** Der MoTeC-Export hat nur einen Wert pro Rad, keine Innen/Mitte/Außen-Werte. Deshalb gibt es keine Sturz-Empfehlung aus Temperaturen.
- **Balance:** Aus dem MoTeC-File werden Unter- und Übersteuern aus Lenkreaktion, Gegenlenken und Raddrehzahlen abgeleitet,
  Schräglaufwinkel exportiert ACC dort nicht. Einzelne Kurven sind deshalb mit Vorsicht zu lesen. Mit der Live-Auswertung kommen die Schräglaufwinkel dazu.
- **Live-Auswertung:** Die Schwellen für den Schräglauf (vorne − hinten > 1° = Untersteuern, < −0,5° = Übersteuern) sind noch nicht an echten
  Live-Sessions kalibriert. Sie stehen als `SA_US`/`SA_OS` in `analysis.py`.
- **Click-Richtungen:** Prüf sie im Garage-Screen kurz nach.
- **Datenmenge:** Bei nur 1 gültigen Runde sind die Reifenwerte unsicher. Am besten 3 oder mehr saubere Runden fahren.
- **Getestet** mit echten Aufnahmen: AMR V8 Vantage und McLaren 720S Evo in Barcelona, am Nürburgring und in Silverstone.

## Für Entwickler

```
pip install -r requirements.txt
python -m accanalyzer             # Fenster starten
python -m pytest tests            # Tests (mit Beispielaufnahme, falls lokal vorhanden)
build_windows.bat                 # .exe lokal bauen -> dist\ACC-Analyzer.exe
python tools/make_icon.py         # Programm-Icon neu zeichnen
```

- **Build:** Jeder Push auf `main` baut die .exe per GitHub Actions. Ein Tag `v*`, z. B. `git tag v1.0.0 && git push --tags`,
  legt zusätzlich ein **Release** mit der .exe an.
- **Struktur** (`accanalyzer/`):
    - `ldimport.py`: MoTeC lesen, Sessions und Runden erkennen.
    - `analysis.py`: Befunde und Empfehlungen.
    - `setupio.py`: Setup lesen, ändern, im ACC-Format schreiben.
    - `livelog.py`: Live-Mitschnitt (Thread, liest ACC mit 25 Hz).
    - `compare.py`: Vergleich mit einer Referenzrunde.
    - `livebalance.py`: Unter-/Übersteuern in Echtzeit mit Warnton.
    - `livetraffic.py`: Verkehr von hinten: Zeitabstand aus den Koordinaten, Meldung beim Herankommen.
    - `livegrip.py`: Ton bei blockierenden / durchdrehenden Rädern und TC/ABS im Dauereinsatz.
    - `livedash.py` / `gui_dash.py`: Renn-Anzeige (Werte und Farbstufen / großer Reiter und eigenes Fenster).
    - `theme.py`: Farbschema und Schriften für alle Reiter.
    - `livefocus.py`: Fokus-Wächter: holt ACC nach vorne, wenn ihm während der Fahrt der Fokus genommen wird, und protokolliert den Verursacher.
    - `fueldb.py`: Sprit-Datenbank: Verbrauch und Rundenzeit je Wagen + Strecke, live Runde für Runde gemessen (`LiveFuel`).
    - `telemetry99.py`: Telemetrie-Runden in allen ACC-Setups auf 99 setzen.
    - `config.py`: gemeinsame Einstellungsdatei (`einstellungen.json`).
    - `livesession.py`: Puffer der laufenden Session und Umbau ins Analyse-Format (Live-Auswertung).
    - `shm.py`: ACC Shared Memory (nur lesen).
    - `report.py`: Markdown/HTML und Diagramme.
    - `gui.py`: das Fenster.

## Lizenz & Quellen

- **Lizenz:** [GPL-3.0](LICENSE).
- `accanalyzer/vendor/ldparser.py` stammt von [gotzl/ldparser](https://github.com/gotzl/ldparser) (GPL-3.0). Deshalb steht auch das Gesamtprojekt unter GPL-3.0.
- `accanalyzer/knowledge.py` basiert auf [Setup Ripple](https://github.com/jojojing-dev/setup-ripple) von JojoJing (MIT, Lizenztext in `accanalyzer/vendor/`).
  Übernommen sind Fix-Pakete, Setup-JSON-Pfade, Click-Deltas, Druckfenster und Symptom-Ursachen, ins Deutsche übertragen und teils kombiniert.
- Assetto Corsa Competizione ist eine Marke von Kunos Simulazioni / 505 Games. Dieses Projekt steht in keiner Verbindung dazu.
