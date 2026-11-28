# Citizen — Schreiben verstehen, Fristen prüfen, Beratung vorbereiten

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688.svg)](pyproject.toml)

Citizen ist ein freies, MIT-lizenziertes Python/FastAPI-Backend für Menschen,
die **ihre eigene rechtliche Angelegenheit** verstehen und einen Termin bei
einer Beratungsstelle oder einer Anwältin bzw. einem Anwalt vorbereiten.
Die Software verbindet Dokumentaufnahme, evidenzgebundene KI-Analyse,
deterministische Frist- und Rechenprüfungen sowie Dokumententwürfe und
Termin-Dossiers. Citizen bereitet vor; Menschen prüfen und entscheiden.

**Rechtsinformation, keine Rechtsberatung:** Maßgeblich sind die Hinweise,
Grenzen und Datenschutzanforderungen in [DISCLAIMER_DE.md](DISCLAIMER_DE.md)
(englisch: [DISCLAIMER_EN.md](DISCLAIMER_EN.md)). Erzeugte Aktionsdokumente
bleiben Entwürfe. Nicht bestätigte Angaben behalten `[BITTE PRÜFEN]`-Platzhalter;
Citizen reicht nichts automatisch ein und wahrt durch einen Entwurf keine Frist.

## Aktueller Stand

Stand: **2026-11-28**. Die Modulfreigabe ist in
[D-082](docs/decisions/D-082-owner-module-approval.md) dokumentiert.

| Bereich | Implementierter Stand |
|---|---|
| **Backend** | Kern `3.14.0`, Modul-API bis `3.12`; REST/SSE unter `/api/v1` und lokaler, ausschließlich lesender stdio-MCP-Server |
| **Module** | Elf implementierte, vom Projekteigentümer evaluierte und freigegebene/unterstützte Rechtsgebietsmodule, alle Stufe `verified`; zusätzlich `andere`, freigegeben nur als Routing-Auffangbereich |
| **Modulauswahl** | Kein Standardmodul, kein implizites Laden von Sozialrecht. Der Backend-Fallback wurde entfernt; Anfragen verwenden die ausdrücklich gewählten Bereiche (D-070) |
| **Dossier und Bürgersprache** | Implementiert: Chronologie, Checklisten, Fragen für den Termin, JSON/PDF-Dossiers und statische mehrsprachige Erklärungen |
| **Modulplattform** | Implementiert: Modulvalidierung, versionierte Parameter, Errata, signierte Parameterupdates, Korpus-Änderungserkennung und Zitierprüfung |
| **Disclaimer** | Aktuelle Bestätigungsfassung: `v3.12.0` |
| **Oberfläche** | Separates Repository [playa77/citizen-gui](https://github.com/playa77/citizen-gui); kein Frontend in diesem Backend-Repository |

Die Backend-Voraussetzung für ausdrückliche Modulauswahl ist abgeschlossen.
GUI-Startauswahl, ausdrückliches **„Letzte Sitzung wiederherstellen“** und
gemeinsame Backend-/GUI-Abnahme sind in [TODO.md](TODO.md), Schritt 1,
weiterhin separat offen. Nach der Fortsetzungsentscheidung des Eigentümers
wurden WP-130 bis WP-139 dennoch umgesetzt; diese Module sind inzwischen
evaluiert und freigegeben. Sie sind keine geplanten Stub-Module mehr.
Siehe [D-069](docs/decisions/D-069-module-selection-and-session-restore.md),
[D-070](docs/decisions/D-070-explicit-backend-module-scope.md) und den
[Modulkatalog](docs/module-catalog.md).

## Rechtsgebiete und Module

Alle Rechtsgebietsmodule sind gleichberechtigt. Installation, Betriebsfreigabe
und Reifegrad bestimmen **nicht** die Modulauswahl einer Sitzung. Clients
übergeben die gewählten oder ausdrücklich wiederhergestellten Bereiche.
Eine leere oder fehlende Auswahl lädt kein Ersatzmodul; ohne nutzbares
Prompt-Profil bleibt die Vorbereitung deterministisch und verlangt eine Auswahl.
Unbekannte oder deaktivierte Module werden nicht stillschweigend ersetzt.

| Modul | Version | Unterstützter Schwerpunkt | Status |
|---|---|---|---|
| [`sozialrecht`](modules/sozialrecht/module.yaml) | `1.5.1` | SGB-II-Bescheide, SGB X/SGG, qualifizierte Fristen und Leistungsberechnung | Freigegeben/unterstützt (`verified`) |
| [`schuldnerrecht`](modules/schuldnerrecht/module.yaml) | `0.2.1` | Gerichtliche Reaktionsfristen, Pfändung/P-Konto, begrenzte Inkasso- und Verjährungsprüfungen | Freigegeben/unterstützt (`verified`) |
| [`mietrecht`](modules/mietrecht/module.yaml) | `0.2.1` | Wohnraummiete: qualifizierte Fristen, Mieterhöhung, Betriebskosten und vorbereitende Entwürfe | Freigegeben/unterstützt (`verified`) |
| [`arbeitsrecht`](modules/arbeitsrecht/module.yaml) | `0.2.1` | Eigene Angelegenheit als beschäftigte Person: Kündigung, Meldetermine, Lohn und Urlaub | Freigegeben/unterstützt (`verified`) |
| [`vertragsrecht`](modules/vertragsrecht/module.yaml) | `0.2.1` | Verbraucherverträge: Widerruf, Mängel, Kündigung, Zinsen und Fluggastrechte | Freigegeben/unterstützt (`verified`) |
| [`verkehrsrecht`](modules/verkehrsrecht/module.yaml) | `0.1.1` | Eigene Verkehrsordnungswidrigkeit: Einspruch und ausgewählte Bußgeld-/Fahrverbotsprüfungen | Freigegeben/unterstützt (`verified`) |
| [`familienrecht`](modules/familienrecht/module.yaml) | `0.3.1` | Qualifizierte FamFG-Beschwerde, gesetzlicher Mindestunterhalt und Unterhaltsvorschuss | Freigegeben/unterstützt (`verified`) |
| [`aufenthaltsrecht`](modules/aufenthaltsrecht/module.yaml) | `0.1.1` | Eigener Aufenthalt, Asyl-Fristschutz und dringende Verweisung an fachliche Hilfe | Freigegeben/unterstützt (`verified`) |
| [`steuerrecht`](modules/steuerrecht/module.yaml) | `0.1.1` | Eigene Einkommensteuerangelegenheit: qualifizierte AO-Fristen und begrenzte 2026-Rechenprüfungen | Freigegeben/unterstützt (`verified`) |
| [`erbrecht`](modules/erbrecht/module.yaml) | `0.3.1` | Erbschaft/Schenkung: Ausschlagung, begrenzte Erbquoten-, Pflichtteils- und Steuerprüfungen | Freigegeben/unterstützt (`verified`) |
| [`strafrecht`](modules/strafrecht/module.yaml) | `0.3.1` | Eigene Strafsache: qualifizierte Verfahrensfristen und Vorbereitung fachlicher Hilfe; nur lokale KI | Freigegeben/unterstützt (`verified`) |
| [`andere`](modules/andere/module.yaml) | `0.1.2` | Routing für Anliegen ohne eigenes Fachmodul; keine Frist- oder Rechenengines | Routing freigegeben; technische Stufe `experimental` |

Die Freigabe gilt innerhalb der jeweils dokumentierten Grenzen. Sie ist kein
Nachweis vollständiger Quellenabdeckung, erfolgter Korpusbefüllung einer
Installation, neuer Live-Inferenzmessungen oder einer Rechtsgrundlage für die
Verarbeitung konkreter Daten. Sonderfälle, fehlende Voraussetzungen und
unbestätigte Angaben können eine Berechnung ausschließen. Fachliche Hilfe
bleibt insbesondere bei kritischen Fristen erforderlich.

Statische Modultexte sind als `reviewed`, Modulparameter als `verified`
gekennzeichnet. Erzeugte Dokumente und fallbezogene vorläufige Ergebnisse
behalten ihre eigenen Prüf- und Bestätigungsvorbehalte. Die statischen
Kernzusammenfassungen des Disclaimers behalten ihren separaten Review-Status.

`schenkungsrecht` ist ein Alias von `erbrecht`. `verwaltungsrecht` bezeichnet
die Verfahrensbibliothek des Kerns und ist kein eigenes Rechtsgebietsmodul.

## Implementierte Funktionen

- **Dokumentaufnahme und OCR:** PDF, JPG/PNG, TXT, HTML und EML, standardmäßig
  bis 25 MB; lokale Textextraktion bzw. OCR mit pdfplumber, PyMuPDF und
  Tesseract. Erkannten Text vor der Analyse prüfen und bestätigen; direkte
  Textanfragen an die Analyse-API erzwingen diesen Client-Schritt nicht.
- **Analyse mit SSE-Fortschritt:** fallbezogene Einordnung, Recherche,
  belegte Befunde, Gegenprüfung und weitere fallgebundene Rückfragen.
  Zitatbindungen werden gegen Quelltext geprüft; nicht verifizierbare
  Bindungen werden gekennzeichnet. KI-Ausgaben können Fehler enthalten.
- **Deterministische Engines:** modulbezogene Fristregeln, Feiertage und
  Rollover sowie reine, parameterbasierte Rechenwerke. Fehlende oder nicht
  unterstützte Voraussetzungen führen zu Prüfhinweisen statt geratenen Daten.
- **Aktionsdokumente:** modulbezogene Vorlagen als prüfbedürftige Entwürfe,
  mit Provenienz, bestätigten Befunden und Platzhaltern für offene Angaben.
- **Termin-Dossier:** editierbare Chronologie, Dokumenten-Checkliste,
  Fristen, Befunde, Rechenergebnisse, Fragen und Entwürfe; JSON und PDF.
- **Bürgersprache:** statische Texte pro Modul, Befund und Frist, mit
  deterministisch gefüllten Platzhaltern. DE, EN und Leichte Sprache sind
  vorhanden; Aufenthaltsrecht bietet zusätzlich AR, FA, UK, TR und RU.
- **Gesetzeskorpus:** hierarchische Chunks, PostgreSQL/pgvector-Suche,
  Keyword-Fallback, explizite Quellenauswahl und Rechtsstand-/Frischeanzeigen.
- **Prüfstand:** synthetische Modul-Goldsets, Offline-Dossier-/Textprüfungen,
  Live-Pipeline-Evaluation und gespeicherte Reports. Offline-Prüfungen belegen
  keine Live-Inferenzqualität.
- **Modulwartung:** Manifestvalidierung, Errata, signierte Parameterupdates
  mit Replay-/Rollback-Schutz, Korpus-Änderungserkennung und getrennte
  Aktualisierungsprotokolle. Der mitgelieferte Update-Vertrauensspeicher ist
  leer; ohne eingerichteten öffentlichen Schlüssel verifiziert kein Feed.
- **Lesender MCP-Zugang:** `python -m app.mcp` stellt Modul- und Fristenkataloge,
  Korpusstatus, gespeicherte Gesetzestexte und Zitierprüfungen über stdio bereit, ohne Netzwerkport und
  ohne Analyse-, Upload- oder Schreibwerkzeuge.

## Architektur und Daten

| Ebene | Umsetzung |
|---|---|
| Backend | Python 3.11+, FastAPI, Uvicorn, REST/SSE |
| Datenbank | Ausschließlich PostgreSQL 16 mit pgvector; Embeddings `Vector(1536)` |
| Persistenz | SQLAlchemy 2 async; eine Alembic-Kette mit 20 Revisionsdateien, aktuell bis `024_criminal_sources` |
| Module | Manifest, SDK, modulbezogene Quellen, Fristen, Parameter, Rechner, Vorlagen und Goldsets |
| Inferenz | Profilbasierte Egress-Prüfung, Pseudonymisierung, konfigurierbare Modelle und harte Zeitlimits |
| Qualitätswerkzeuge | Ruff, striktes mypy, pytest, Modulvalidator und deterministische Evaluatoren |

[app/db/models.py](app/db/models.py) definiert 18 Anwendungstabellen:

| Bereich | Tabellen |
|---|---|
| Korpus | `legal_source`, `legal_chunk`, `chunk_embedding` |
| Fälle und Belege | `case_run`, `case_run_area`, `pipeline_stage_log`, `claim`, `evidence_binding` |
| Parameter und Cache | `legal_parameter`, `cache_entry` |
| Gespräche und Aufnahme | `conversation`, `conversation_message`, `conversation_document`, `intake_session` |
| Module und Dossiers | `legal_module`, `case_dossier`, `module_update`, `corpus_source_watch` |

Der Quellkatalog enthält **55 Quellschlüssel**. Diese Zahl bezeichnet den
Katalog, keine Zusicherung vollständiger Abrufbarkeit oder gespeicherter
Inhalte. Adapter, Quellenabdeckung und ausgeschlossene Tabellen/Anhänge
unterscheiden sich je Quelle. Maßgeblich sind
[app/services/corpus.py](app/services/corpus.py), die Moduldateien und
`GET /api/v1/corpus/available-sources` bzw. `/api/v1/corpus/health`.

## Modulauswahl, Datenschutz und Inferenz

`ENABLED_MODULES` kann die verfügbaren Module ausdrücklich begrenzen. Ohne
diese Einstellung aktiviert die bestehende Tier-Regel in `dev`/`self`
`experimental` und `verified`, in `provider` nur `verified`. Durch die
Freigabe sind daher alle elf Rechtsgebietsmodule in `provider` standardmäßig
verfügbar. Die Auswahl für eine Anfrage bleibt davon unabhängig.

Die Betriebsmodi `dev`, `self` und `provider` und ihre rechtliche Einordnung
sind in [DISCLAIMER_DE.md](DISCLAIMER_DE.md), Teil C, beschrieben. In `dev`
verlangt der Start `CITIZEN_SYNTHETIC_DATA_ONLY=true`; Dokumentuploads benötigen
zusätzlich `X-Document-Tag: synthetic` oder `goldset`.

Dokumente und Falldaten liegen in der Datenbank der Installation. Externe
Inferenz und Embeddings sind separate Datenübermittlungen und hängen vom
aktiven Profil ab. Direkte Identifikatoren werden vor externer Verarbeitung
lokal pseudonymisiert; ein Egress-Guard prüft erlaubte Ziele und
Profilvoraussetzungen. Profilangaben ersetzen weder tatsächliche Verträge noch
die Prüfung der Datenverarbeitung. Profile stehen in
[config/inference_profiles.yaml](config/inference_profiles.yaml):

| Profil | Mitgelieferte Konfiguration |
|---|---|
| `eu-avv` | Standardprofil; EU-/AVV-Metadaten, erforderliche Pseudonymisierung und Host-Allowlist |
| `extern-openrouter` | Externes Entwicklungsprofil; kein als unterzeichnet deklarierter AVV, daher standardmäßig durch die AVV-Prüfung blockiert |
| `on-prem` | Lokaler OpenAI-kompatibler Kandidat; mitgeliefert deaktiviert, nicht durch die Modulfreigabe aktiviert |

**Strafrecht verlangt lokale KI**, auch bei gemischter Modulauswahl:
geeignetes aktiviertes lokales Analyse- **und** Embeddingprofil, ohne externe
Fallbacks oder Einwilligungs-Override. Ohne geeignete Konfiguration bleibt die
Vorbereitung deterministisch. Unzureichend zugeordnete Gesprächs-/Dokumentpfade
sind ebenfalls auf lokale Verarbeitung beschränkt. Die technische Sperre
schafft keine Rechtsgrundlage nach Art. 10 DSGVO; siehe
[D-081](docs/decisions/D-081-wp139-criminal-implementation.md).

Geschützte HTTP-Anfragen benötigen `X-Disclaimer-Ack: v3.12.0`.
Dieser Header dokumentiert Kenntnisnahme und ist keine Benutzeranmeldung.
Die vorhandene Rate-Limit-Middleware ist derzeit nicht eingebunden.
Betrieb, Zugangsschutz und Sicherung beschreibt [DEPLOYMENT.md](DEPLOYMENT.md).

## Einrichtung

Benötigt werden Python 3.11+ und PostgreSQL 16 mit pgvector. Für lokale OCR
sind Tesseract einschließlich deutscher Sprachdaten nötig; die
Pseudonymisierung verwendet spaCy mit `de_core_news_lg`. Der Docker-Build
installiert Tesseract, provisioniert dieses spaCy-Modell aber nicht automatisch.
Inferenzzugang und Embedding-Endpunkt müssen zum gewählten Profil passen.

### Lokale Entwicklung

Eine vorhandene Projektumgebung wiederverwenden. Bei einer neuen Installation:

```bash
git clone https://github.com/playa77/citizen.git
cd citizen
uv venv .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
python -m spacy download de_core_news_lg
cp .env.example .env
```

`.env` anhand von [.env.example](.env.example) bearbeiten: mindestens die
Datenbank und die benötigten Inferenzzugänge konfigurieren. Für synthetische
Entwicklung bleiben `DEPLOYMENT_MODE=dev` und
`CITIZEN_SYNTHETIC_DATA_ONLY=true` gesetzt. `.env` und `.secret_salt` nicht
veröffentlichen. Danach:

```bash
alembic upgrade head
python -m scripts.seed_module_parameters
uvicorn app.main:app --reload
```

Das Parameter-Seeding schreibt die Modulwerte und Review-Metadaten in die
konfigurierte Datenbank; es befüllt keinen Gesetzeskorpus.

### Docker Compose

Die mitgelieferte Compose-Datei stellt App und PostgreSQL/pgvector bereit.
Sie ist eine Entwicklungsbasis; vor dauerhafter Nutzung insbesondere
Datenpersistenz, Backups und Zugriffsschutz gemäß Deployment-Anleitung prüfen.
Nach Erstellen und Konfigurieren der `.env`:

```bash
docker compose up -d --build
docker compose exec citizen-app alembic upgrade head
docker compose exec citizen-app python -m scripts.seed_module_parameters
```

Das spaCy-Modell muss auch im verwendeten Container verfügbar sein.
`docker compose down` stoppt den Stack. Die API bietet `/health`, `/docs`,
`/redoc` und `/openapi.json`; der normale lokale Einstieg ist Port 8000.

### Korpus ausdrücklich befüllen

Ohne Laufzeit-Auswahl, `CORPUS_SOURCES` oder einmalige Job-Auswahl ist die
Quellenliste **leer**. Es gibt keinen Sozialrecht-Fallback. Eine gespeicherte
leere Auswahl bleibt leer. Quellen werden getrennt von der Sitzungsauswahl
verwaltet; ein Korpusupdate wählt keine Module für eine Person.

Korpusabruf und Embeddings erzeugen Netzwerkverkehr und können Inferenzkosten
verursachen. Nur die ausdrücklich benötigten Quellen auswählen. Beispiel für
eine einmalige Befüllung bei **ausdrücklich gewähltem Sozialrecht**:

```bash
curl -X POST http://localhost:8000/api/v1/corpus/update \
  -H 'X-Disclaimer-Ack: v3.12.0' \
  -H 'Content-Type: application/json' \
  -d '{"sources":["sgb2","sgbx"]}'
```

Die Antwort liefert eine Job-ID. Fortschritt über
`GET /api/v1/corpus/status/{job_id}`, Ergebnis über `/api/v1/corpus/health`
prüfen. Für dauerhafte Quellenauswahl dient `PUT /api/v1/corpus/sources`.

## API und MCP

Vollständige Anfragen, SSE-Ereignisse und Fehlerverträge:
[API_DOCUMENTATION.md](API_DOCUMENTATION.md). Wichtige Einstiegspunkte:

| Zweck | Methode und Pfad |
|---|---|
| Modulkatalog und Moduldetails | `GET /api/v1/modules`, `GET /api/v1/modules/{module_id}` |
| Aufnahme und OCR | `POST /api/v1/ingest`, `GET /api/v1/ocr/assess` |
| Analyse mit ausdrücklicher Bereichsauswahl | `POST /api/v1/analyze` mit `legal_areas` |
| Fälle, Befunde und Bestätigungen | `/api/v1/cases`, `/api/v1/cases/{case_id}/adjudicate` |
| Fallgebundener Chat / Neubewertung | `POST /api/v1/cases/{case_id}/chat`, `POST /api/v1/cases/{case_id}/reevaluate` |
| Gespräche | `/api/v1/conversations` und untergeordnete Nachrichten-/Dokumentpfade |
| Aufnahmeinterview | `/api/v1/intake/start` und zugehörige Interviewpfade |
| Aktionsdokumente | `GET /api/v1/documents/generator-options/{case_run_id}`, `POST /api/v1/documents/generate` |
| Dossier und Chronologie | `GET`/`POST /api/v1/cases/{case_id}/dossier`, `GET`/`PUT /api/v1/cases/{case_id}/dossier/chronology` |
| Bürgersprache | `GET /api/v1/cases/{case_id}/plain`, `GET /api/v1/modules/{module_id}/plain` |
| Modulprüffälle und Errata | `GET /api/v1/modules/{module_id}/goldset`, `GET /api/v1/modules/{module_id}/errata/{erratum_id}/cases` |
| Zitierprüfung | `POST /api/v1/citations/verify` |
| Korpusverwaltung | `/api/v1/corpus/available-sources`, `/sources`, `/update`, `/status/{job_id}`, `/health` |
| Hinweise und Betriebszustand | `/api/v1/meta/disclaimer/version`, `/disclaimer/plain`, `/privacy`, `/active-profile`, `/deployment-mode` |

`/api/v1/goldset` bleibt ein Legacy-Zugang zum konfigurierten
Sozialrecht-Prüfdatensatz; er ist keine Standardmodulauswahl. Neue Clients
verwenden die modulbezogenen Goldset-Endpunkte.

Für den lokalen, lesenden MCP-Server in der konfigurierten Projektumgebung:

```bash
python -m app.mcp
```

stdout ist für das MCP-Protokoll reserviert; Logs gehen nach stderr.
Korpuswerkzeuge benötigen die konfigurierte Datenbank.

## Konfiguration

[app/core/config.py](app/core/config.py) definiert die tatsächlichen
Einstellungsstandards; [.env.example](.env.example) ist die Einrichtungsvorlage.

| Einstellung | Standard | Bedeutung |
|---|---|---|
| `DEPLOYMENT_MODE` | `dev` | Betriebsmodus; `dev` verlangt zusätzlich die explizite Synthetikfreigabe |
| `CITIZEN_SYNTHETIC_DATA_ONLY` | `false` | Startschutz; die Entwicklungsvorlage setzt den Wert auf `true` |
| `INFERENCE_PROFILE` | `eu-avv` | Aktives Inferenzprofil |
| `ENABLED_MODULES` | ungesetzt | Tier-Regel; ausdrücklich gesetzte Liste überschreibt sie, auch `[]` |
| `CORPUS_SOURCES` | ungesetzt → `[]` | Keine implizite Korpusbefüllung; gespeicherte Auswahl bzw. Job-Auswahl hat Vorrang |
| `DISCLAIMER_VERSION` | `v3.12.0` | Erforderliche Kenntnisnahmefassung |
| `ENABLE_CALCULATION_CHECK` | `true` | Modulbezogene deterministische Rechenprüfung |
| `PIPELINE_TIMEOUT_SEC` | `480` | Hartes Pipeline-Zeitlimit; Proxy-/Stufenbudgets müssen dazu passen |
| `RETRIEVAL_MODE` / `TOP_K_RETRIEVAL` | `per_question` / `10` | Retrievalstrategie und Chunk-Limit |
| `ENABLE_OCR_LLM_SYNTHESIS` | `false` | Optionale KI-Synthese von OCR-Ergebnissen; Inferenzrichtlinien gelten weiter |
| `GOLDSET_PATH` | `modules/sozialrecht/goldset/goldset-v0.1.0.yaml` | Datensatz des Legacy-Prüfstandszugangs; keine Sitzungsauswahl |
| `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW` | `0` / `60` | Vorhandene, derzeit nicht eingebundene Rate-Limit-Komponente |
| `UPDATE_TRUST_FILE` | `config/update-trust.yaml` | Öffentliche Vertrauensschlüssel für signierte Parameterupdates |

## Prüfung und Tests

Die Unit- **und** Integrationstests benötigen PostgreSQL 16/pgvector.
Ohne gesetzte `DATABASE_URL` startet `tests/conftest.py` einen Testcontainer
und migriert ihn; dafür werden Docker und die Dev-Abhängigkeiten benötigt.
Eine explizite `DATABASE_URL` darf für Tests nur auf eine entbehrliche
Testdatenbank zeigen; diese vorher mit `alembic upgrade head` migrieren.

```bash
ruff check app/
ruff format --check app/
mypy app/
python scripts/check_purpose_drift.py
pytest tests/unit/
pytest tests/integration/
```

CI prüft Python 3.11 und 3.12. Unter Python 3.12 verwendet CI
`mypy app/ --python-version 3.12`, damit die NumPy-Stubs zum Ziel passen.

Offline-Prüfungen ohne Datenbank, API-Schlüssel oder Inferenz:

```bash
python -m scripts.validate_module --all
python -m pytest --noconftest tests/offline/
python -m eval.dossier_eval --module sozialrecht
python -m eval.plain_eval --module sozialrecht
```

`sozialrecht` ist hier nur ein ausdrücklich gewähltes Beispiel; die Evaluatoren
nehmen jedes entsprechende Rechtsgebietsmodul über `--module` an.

**Live-Evaluation ist separat:** `python -m eval.runner --module <modul> --save`
führt die echte Pipeline mit Datenbank und Inferenz aus. Vorher einen eigenen
Testschlüssel, explizit erlaubte Umgebungsvariablen, begrenzte Aufrufzahl,
Parallelität, Zeit und Kosten sowie eine Abbruchmöglichkeit festlegen.
Keine Entwickler-Agent-Zugangsdaten verwenden. Mit `--rescore <outputs.json>`
können gespeicherte Ausgaben ohne neue Pipeline-/Inferenzaufrufe bewertet werden.

Die lokale Verifikation der Modulfreigabe vom 2026-11-28 ergab 2.429 bestandene
Unit-/Integrationstests bei vier Skips, 23 bestandene Offline-Regressionen und
22 bestandene Dossier-/Bürgersprache-Gates. Reports für die Modulversionen
liegen unter `modules/<id>/goldset/reports/`; Kontext und Grenzen stehen in D-082.
Das ist ein datierter Prüfstand, keine Zusage über beliebige Installationen.

## Orientierung im Repository

```text
app/api/routes/       REST-/SSE-Endpunkte
app/core/             Konfiguration, Pipeline und Modellrouting
app/modules/          Registry, Manifestvertrag, SDK und Modulauflösung
app/services/         Retrieval, OCR, Pseudonymisierung, Inferenz und Dokumente
app/fristen/          Deterministischer Fristenkern
app/dossier/          Dossieraufbau und JSON-/PDF-Ausgabe
app/plain/            Statische Bürgersprache und deterministisches Rendering
app/citations/        Zitierprüfung
app/updates/          Signierte Parameterupdates
app/mcp/              Lesender stdio-MCP-Server
app/db/               PostgreSQL-Modelle und Sessions
alembic/versions/     Eine lineare Migrationskette
modules/              Elf Rechtsgebietsmodule plus Routing-Auffangbereich
config/               Inferenzprofile und Update-Vertrauensspeicher
eval/                 Offline-/Live-Evaluatoren
tests/                Unit-, Integrations- und Offline-Prüfungen
scripts/              Validierung, Seeding und Wartung
docs/decisions/       Aktuelle Entscheidungsnachweise
docs/                 Modulkatalog, Authoring-Anleitung und Roadmaps
```

Weiterführend: [API-Vertrag](API_DOCUMENTATION.md),
[Betrieb](DEPLOYMENT.md), [Module schreiben](docs/MODULE-AUTHORING.md),
[Modulkatalog](docs/module-catalog.md), [offene Aufgaben](TODO.md) und
[Roadmap](docs/roadmap-v3.0.0.md).

## Lizenz

[MIT-Lizenz](LICENSE). Zweck und Hinweise:
[DISCLAIMER_DE.md](DISCLAIMER_DE.md) / [DISCLAIMER_EN.md](DISCLAIMER_EN.md).
