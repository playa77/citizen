# Erbrecht 0.3.1 — freigegeben/unterstützt

**Status:** Approved and supported after owner evaluation on 2026-11-28; tier `verified`. See [D-082](../../docs/decisions/D-082-owner-module-approval.md).


WP-138 unterstützt eigene Erb- und Schenkungsangelegenheiten mit beleggebundener Vorbereitung. `schenkungsrecht` bleibt Alias mit eigenen Intake-/Corpus-Zeilen; keine automatische Modulauswahl.

Bestätigte inländische gesetzliche Erbfolge ist auf lebende Kinder ohne Repräsentation und unterstützte Ehekonstellationen begrenzt. Pflichtteil ist nur eine bedingte Vergleichsrechnung, keine Anspruchsfeststellung. Steuerrechnungen verlangen bestätigte Klasse, Werte und Ausschluss nicht unterstützter Regime; kein automatischer Zehnjahres-Neustart. Verjährung wird getrennt für gewöhnliche Pflichtteilsansprüche und Beschenktenansprüche besprochen, ohne abschließendes Datum.

Ausschlagungs- und Erwerbsanzeigefristen brauchen jeweils gesondert bestätigte Kenntnis und Regelqualifikationen; Tod allein reicht nicht. Gerichtliche/notarielle Form und rechtzeitiger Eingang bleiben persönlich zu klären. Vorbereitungsblätter reichen nichts ein. Keine Testamentserrichtung oder verbindliche Testamentsauslegung; Erbschein nur als beleggebundene Beratungsvorbereitung.

Parameter und statische DE/EN/de-LS-Texte sind nach Eigentümerprüfung freigegeben (D-082). Corpus-Befüllung und Live-Qualität werden dadurch nicht nachgewiesen. Quellenprüfung: `sources/verification-2026-11-28.md`.

Die automatische Dokumentauswahl liefert ein neutrales Beratungsblatt, da der bestehende generische Selektor das Anliegen nicht sicher unterscheiden kann. Auskunftsentwurf und Ausschlagungsblatt bleiben ausdrücklich wählbar; steuerliche Anzeige ist ein getrenntes Thema.

## Deterministischer Rechenumfang (2026)

| Prüfung | Unterstützter Umfang | Nicht automatisch berechnet |
|---|---|---|
| Gesetzliche Erbquote | Mindestens ein lebendes Kind, alle Kinder lebend; kein Ehegatte oder bestätigte Zugewinngemeinschaft/Gütertrennung; bestätigte gesetzliche Erbfolge ohne verdrängende Verfügung | Repräsentation verstorbener Kinder, kinderlose Konstellation, Gütergemeinschaft, streitige Stellung, Verzicht, Auslands-/Höfeordnung |
| Pflichtteil | Bedingte halbe gesetzliche Quote und exakter Bruchteil des bestätigten Nettonachlasses; Kind oder unterstützter Ehegattenfall | Ehegattenpflichtteil bei Zugewinngemeinschaft (§1371 Abs.2); Ergänzung, Anrechnung, Ausgleichung, Anspruchsfeststellung; für Kinder bei Zugewinn muss der Ehegatte erben |
| Erb-/Schenkungsteuer | Bestätigter steuerlicher Nettoerwerb vor persönlichem Freibetrag; unbeschränkte Steuerpflicht; Ehegatte, Kind/Stiefkind, Geschwister, ausdrücklich bestätigte sonstige Klasse III; Eltern nur von Todes wegen | Enkel/andere Beziehungen, Eltern-Schenkung, Vorerwerbe desselben Zuwendenden, Bewertungsfragen, Sondervermögen/Befreiungen/weitere Abzüge, Auslands-/Abkommensbezug |
| Steuerarithmetik | Persönlicher Freibetrag; Abrundung auf volle 100 Euro; §§15/16/19 ErbStG einschließlich Härteausgleich | Vollständige Steuerfestsetzung oder Prüfung unbekannter Steuerklassen |
| Verjährung | Getrennte Hinweise zu gewöhnlichem Pflichtteil (§§195/199 BGB) und Anspruch gegen Beschenkte (§2332 BGB) | Kein abschließendes Datum; Kenntnis, Höchstfristen, Hemmung und Neubeginn individuell prüfen |

Rechner übernehmen nur einen eindeutigen `CITIZEN_INHERITANCE_FACTS:`-JSON-Block
mit ausdrücklich bestätigten Eingaben. Fehlende/falsche Bestätigungen, unbekannte
Felder, doppelte Schlüssel/Blöcke, nicht unterstützte Jahre oder fehlende Parameter
ergeben `unavailable`. Eine Modellantwort bestätigt keine Tatsachen.
Die öffentliche Intake-Schema enthält zusätzlich Termin-/Fristangaben; diese
gehören nicht in den minimalen Rechenblock.

Fristen nutzen `kenntnis_datum` nur mit passendem `document_type`, jeweils
bestätigten Qualifikationen und Feiertagskalender: 42 Tage/6 Monate für
Ausschlagung, 3 Monate für die qualifizierte Erwerbsanzeige. Jede Auswertung
braucht einen eigenen passenden Kenntnisbezug. Bei Minderjährigkeit,
Handlungsunfähigkeit, Hemmung, Streit, bereits erfolgter Annahme oder ungeklärtem
Auslandsregime gibt es keine definitive Frist. Form und rechtzeitigen Eingang
immer persönlich klären; ein gebuchter Termin reicht nicht.
