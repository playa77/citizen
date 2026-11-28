# Changelog — module `erbrecht`

## 0.3.1 — 2026-11-28

- Owner evaluation completed: approved and supported within existing scope (D-082).
- Tier `verified`; parameter and static-copy review metadata reflect owner approval.
- Provider-mode default eligibility follows the existing tier policy; explicit session selection remains required.

## 0.3.0 — 2026-11-28 (WP-138)

- Experimentelle beleggebundene Erb-/Schenkungsvorbereitung mit bestätigten deterministischen Prüfungen, FamFG-Scope und minimalem Dossier.
- Neutrales Beratungsblatt für automatische Auswahl ohne unterstelltes Anliegen.
- Geschützte Pflichtteil-Auskunft und Ausschlagungs-Vorbereitungsblatt; keine Testamentserrichtung oder wirksame Ausschlagung.
- DE/EN/de-LS-Entwurfstexte und synthetische Offline-Goldsets; menschliche Prüfung bleibt offen.
- Alias, Reihenfolge und Preset-IDs bleiben erhalten; missverständlichen automatischen Zehnjahres-Neustart aus Preset-Beschreibung entfernt.


## 0.2.0 — 2026-11-16 (prompt set 3.0.0, D-060)

- `prompts/profile.yaml`: `issue_terms` gain norm anchors; new
  `result_categories`. MINOR: the rendered stage prompts change.
- Entry backfilled 2026-11-17 (WP-110): the version shipped without a
  changelog entry; found by the new changelog/manifest consistency check.

## 0.1.1 — 2026-11-16 (WP-94)

- `intake.yaml`: every area row declares `order`, its rank in the global
  area-key order (replaces the core's former `LEGAL_AREA_ALLOWED` tuple,
  D-057). Values keep the v2.0.0 order; no behaviour change.

## 0.1.0 — 2026-11-16 (WP-93)

- Stub module at tier `experimental` (D-038): carries the v2.0.0 legacy
  area behaviour extracted from the core — intake keywords/synonyms, corpus
  source-type mapping, prompt profile, BGB § range chunk tags, presets. No engines, no goldset.
