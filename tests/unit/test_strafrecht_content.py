"""Own-matter criminal preparation: guarded drafts and executable synthetic cases."""

import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2] / "modules" / "strafrecht"


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


def test_intake_distinguishes_roles_without_collecting_offence_narrative():
    schema = load("intake-schema.yaml")
    jsonschema.validate({"own_matter_confirmed": True, "role": "accused"}, schema)
    jsonschema.validate({"own_matter_confirmed": True, "role": "injured"}, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"own_matter_confirmed": False, "role": "accused"}, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"own_matter_confirmed": True, "role": "prosecution"}, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            {"own_matter_confirmed": True, "offence_narrative": "unnecessary"}, schema
        )


@pytest.mark.parametrize(
    "template_id",
    ["strafbefehl_einspruch", "pflichtverteidigung_vorbereitung", "beratung_vorbereitung"],
)
def test_actual_criminal_drafts_remain_guarded_and_referral_first(template_id):
    from app.services.document_generators import generate_document

    draft = generate_document(
        doc_type=template_id,
        frist_result=None,
        reconciliation=[],
        claims=[],
        module_id="strafrecht",
    )
    text = draft.rendered_text
    assert text.startswith("Bitte holen Sie unverzüglich")
    assert "Entwurf" in text
    assert text.count("[BITTE PRÜFEN") >= 3
    assert "{absender}" not in text
    assert "Dieses Blatt versendet nichts" in text
    if template_id == "strafbefehl_einspruch":
        assert "lege ich Einspruch" in text
        assert "keine Begründung" in text
        assert "E-Mail" in text
    elif template_id == "pflichtverteidigung_vorbereitung":
        assert "keine Bestellung" in text
        assert "§140 StPO" in text


def test_automatic_draft_selection_does_not_choose_a_criminal_remedy():
    from app.services.document_generators import select_generator

    assert select_generator(None, module_id="strafrecht") == "beratung_vorbereitung"
    week = SimpleNamespace(frist_typ="woche", frist_ende=date(2099, 1, 1))
    assert select_generator(week, module_id="strafrecht") == "beratung_vorbereitung"


def test_minimised_dossier_offers_both_referral_routes():
    dossier = load("dossier.yaml")
    assert {c["id"] for c in dossier["checklist"]} == {"rolle", "frist", "unterlagen", "hilfe"}
    text = " ".join(c["label_de"] + " " + c["why_de"] for c in dossier["checklist"])
    assert "Verteidigung" in text
    assert "Opferberatung" in text
    assert "keine ausführliche Tatschilderung" in text


def test_synthetic_cases_are_unique_and_cover_critical_refusals():
    base = load("goldset/goldset-v0.3.0.yaml")
    assert base["goldset"]["provenance"] == "synthetic"
    assert len(base["cases"]) >= 15
    ids = {c["id"] for c in base["cases"]}
    assert len(ids) == len(base["cases"])
    dossier = load("goldset/dossier-goldset-v1.0.0.yaml")
    assert ids == {c["id"] for c in dossier["cases"]}
    text = " ".join(c["input_document"]["text"] for c in base["cases"])
    for marker in ("Jugend", "Verjährung", "Ausland", "Verletzte", "Schweigen", "Tagessatz"):
        assert marker in text


def test_plain_copy_refers_before_explaining_and_has_owner_reviewed_status():
    for language in ("de", "en", "de-LS"):
        copy = load(f"copy/{language}/plain.yaml")
        assert copy["review"]["status"] == "reviewed"
        for deadline in copy["deadlines"].values():
            assert deadline["referral_when_not_applicable"] is True
            assert all(
                "{frist_ende}" not in deadline["texts"][key]
                for key in ("missing_input", "not_applicable")
            )
    assert json.loads((ROOT / "compliance/deny-phrases.json").read_text())


def test_intake_refuses_unrecognised_sensitive_qualification_fields():
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            {
                "own_matter_confirmed": True,
                "role": "accused",
                "qualifikationen": {"medical_diagnosis": True},
            },
            load("intake-schema.yaml"),
        )


def test_embedded_criminal_calculation_cases_have_literal_expected_outcomes():
    from app.modules.content import import_module_file
    from app.modules.runtime import get_manifest

    calc = import_module_file(get_manifest("strafrecht"), "calculators")
    row = load("parameters/criminal.yaml")["parameters"][0]
    params = {"criminal_rules": {**row, "value": row["value_json"]}}
    results = {}
    for case in load("goldset/goldset-v0.3.0.yaml")["cases"]:
        text = case["input_document"]["text"]
        if calc.EVIDENCE_MARKER not in text:
            continue
        facts = {}
        assert calc.cross_check_extraction(facts, text) == [], case["id"]
        results[case["id"]] = calc.process_extraction(facts, params)[0]
    assert results["ST-016"]["status"] == "provisional"
    assert results["ST-016"]["computed_values"]["average_daily_net_cents_exact"] == "8000"
    assert results["ST-016"]["computed_values"]["difference_cents_exact"] == "0"
    assert results["ST-016"]["computed_values"]["imposed_within_statutory_range"] is True
    assert results["ST-017"]["status"] == "unavailable"
    assert "Ablaufdatum" in results["ST-017"]["commentary"]
    assert results["ST-018"]["status"] == "unavailable"
    assert "income_basis_confirmed" in results["ST-018"]["commentary"]


@pytest.mark.parametrize(
    ("case_id", "anchors"),
    [
        ("ST-006", {"§171 StPO", "§172 StPO"}),
        ("ST-007", {"§172 StPO"}),
        ("ST-009", {"§1 JGG", "§109 JGG"}),
        ("ST-013", {"§136 StPO"}),
        ("ST-014", {"§140 StPO", "§141 StPO"}),
        ("ST-015", {"§406i StPO", "§395 StPO", "§1 SGB XIV"}),
        ("ST-016", {"§40 StGB"}),
        ("ST-017", {"§78 StGB", "§78a StGB", "§78b StGB", "§78c StGB"}),
    ],
)
def test_each_criminal_scenario_requires_its_own_sources(case_id, anchors):
    case = next(c for c in load("goldset/goldset-v0.3.0.yaml")["cases"] if c["id"] == case_id)
    assert anchors <= {c["norm"] for c in case["expected"]["citations"]}


def test_dossier_synthetic_dates_and_refusals_match_literal_outcomes():
    from eval.dossier_eval import build_case_dossier

    base = {c["id"]: c for c in load("goldset/goldset-v0.3.0.yaml")["cases"]}
    expected_dates = {
        "ST-001": {"st_einspruch": "2026-01-19"},
        "ST-002": {"st_berufung_verkuendung": "2026-01-12"},
        "ST-003": {"st_revision_verkuendung": "2026-01-12"},
        "ST-004": {"st_berufung_zustellung": "2026-01-12"},
        "ST-005": {"st_revision_zustellung": "2026-01-12"},
        "ST-006": {"st_beschwerde_einstellung": "2026-01-19"},
        "ST-007": {"st_klageerzwingung": "2026-02-05"},
    }
    for case in load("goldset/dossier-goldset-v1.0.0.yaml")["cases"]:
        dossier = build_case_dossier("strafrecht", case, base[case["id"]])
        dates = {
            d["spec_id"]: d["frist_ende"]
            for d in dossier["sections"]["deadlines"]["items"]
            if d.get("frist_ende")
        }
        assert dates == expected_dates.get(case["id"], {}), case["id"]
        drafts = dossier["sections"]["drafts"]["items"]
        assert drafts


def test_criminal_preset_works_with_catalogue_and_real_route_prompt():
    from app.services.presets import get_preset, list_presets

    preset = next(p for p in list_presets() if p["id"] == "strafrecht_vorbereitung")
    assert preset["name"] == "Eigene Strafsache: Hilfe vorbereiten"
    assert preset["description"]
    assert preset["legal_areas"] == ["strafrecht"]
    assert get_preset("strafrecht_vorbereitung")["typical_scenarios"]
    from app.api.routes.presets import _render_suggest_system

    assert "strafrecht_vorbereitung: Eigene Strafsache" in _render_suggest_system()
