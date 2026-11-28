# Strafrecht 0.3.1 — freigegeben/unterstützt

**Status:** Approved and supported after owner evaluation on 2026-11-28; tier `verified`. See [D-082](../../docs/decisions/D-082-owner-module-approval.md).


WP-139 bereitet eigene Angelegenheiten beschuldigter oder verletzter Personen
vor. Jede fachliche Ausgabe verweist zuerst auf Strafverteidigung oder
Opferberatung. Keine Tätigkeit für Strafverfolgung, keine Verteidigungsstrategie,
Schuldprognose oder verbindliche Rechtsmittelentscheidung.

Qualifizierte Fristen betreffen Strafbefehl (§410 StPO), Berufung (§314), Revision
(§341) und die getrennten Stufen des §172 StPO. Zustellung, Verkündung mit
Anwesenheit und Zugang sind getrennte Ereignisse. Dokumentdatum genügt nicht.
Jugendverfahren, Auslandsbezug, widersprüchliche Angaben und Sonderregime führen
zu fachlicher Hilfe ohne definitive Frist. Fehlende Belehrung bei §172 darf
keine erfundene laufende Frist erzeugen. Form und rechtzeitiger Eingang sind
persönlich zu klären; ein Termin oder dieses Blatt wahrt keine Frist.

Der Rechner verarbeitet nur einen ausdrücklich bestätigten
`CITIZEN_CRIMINAL_FACTS:`-JSON-Block. §40 StGB erlaubt hier nur eine bedingte
Vergleichsrechnung aus einem bestätigten Einkommenszeitraum und den gesetzlichen
Tagessatzgrenzen. Der notwendige Lebensbedarf bleibt individuell zu prüfen.
Kein behaupteter gesetzlicher Monatsdivisor, keine Anzahl der Tagessätze oder
Gesamtstrafe. Verjährung bleibt Information ohne abschließendes Ablaufdatum.

Das neutrale Beratungsblatt ist die automatische Dokumentauswahl. Der ausdrücklich
wählbare Strafbefehl-Einspruch enthält keine Begründung oder Einlassung; das
Pflichtverteidigungsblatt bereitet lediglich die individuelle Prüfung vor. Alle
unbestätigten Aussagen bleiben mit `[BITTE PRÜFEN]` markiert. Nichts wird eingereicht.

Art.10 DSGVO bleibt rechtlich zu prüfen. Die technische Modulrichtlinie erlaubt
nur lokale KI unter einem ausdrücklich aktivierten geeigneten lokalen Profil,
auch bei gemischter Modulauswahl. Kein Einwilligungs-Override und kein externer
Fallback. Das lokale Profil wird nicht durch das Modul aktiviert. Ohne geeignete
lokale KI bleibt deterministische Vorbereitung verfügbar. Rollenbezogene Intake
fragt nur nötige Daten ab, keine ausführliche Tatschilderung.

Parameter und statische DE/EN/de-LS-Texte sind nach Eigentümerprüfung freigegeben (D-082).
Produktive Quellenbefüllung und Live-Qualität werden dadurch nicht nachgewiesen. Quellen:
`sources/verification-2026-11-28.md`. Entscheidung: D-081.
