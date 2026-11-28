"""Offline content contracts for the experimental own-matter inheritance module."""

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2] / "modules" / "erbrecht"


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


def test_manifest_preserves_alias_and_experimental_scope():
    manifest = load("module.yaml")
    assert manifest["version"] == "0.3.0"
    assert manifest["tier"] == "experimental"
    assert manifest["core_api"] == ">=3.11,<4.0"
    assert manifest["legacy_aliases"] == ["schenkungsrecht"]
    assert manifest["scope"]["third_party_assistance"] is False
    assert manifest["intake_schema"] == "intake-schema.yaml"
    intake = load("intake.yaml")
    assert [intake["areas"][a]["order"] for a in ("erbrecht", "schenkungsrecht")] == [20, 30]
    assert len(intake["presets"]) == 4
    assert "famfg" in load("corpus.yaml")["areas"]["erbrecht"]["source_types"]


def test_guarded_documents_do_not_claim_disclaimer_effect():
    templates = load("documents/templates.yaml")["templates"]
    assert set(templates) == {
        "pflichtteil_auskunft",
        "ausschlagung_vorbereitung",
        "beratung_vorbereitung",
    }
    for template in templates.values():
        text = " ".join(part["text"] for part in template["parts"])
        assert "[BITTE PRÜFEN" in text
        assert "Entwurf" in text
    disclaimer = templates["ausschlagung_vorbereitung"]["parts"][0]["text"]
    for word in (
        "keine Ausschlagungserklärung",
        "Nachlassgericht",
        "notariell",
        "E-Mail",
        "rechtzeitig",
    ):
        assert word in disclaimer
    assert "hemmt die Verjährung nicht" in templates["pflichtteil_auskunft"]["parts"][0]["text"]


@pytest.mark.parametrize("language", ["de", "en", "de-LS"])
def test_plain_copy_remains_draft_and_has_closed_categories(language):
    copy = load(f"copy/{language}/plain.yaml")
    assert copy["review"]["status"] == "draft"
    assert set(copy["findings"]) == {
        "frist_pruefen",
        "erbquote_pruefen",
        "steuer_pruefen",
        "einordnung_offen",
    }
    assert len(copy["deadlines"]) == 3


def test_synthetic_cases_have_refusal_and_draft_coverage():
    base = load("goldset/goldset-v0.3.0.yaml")
    cases = base["cases"]
    assert len(cases) >= 15
    assert base["goldset"]["provenance"] == "synthetic"
    assert len({case["id"] for case in cases}) == len(cases)
    texts = " ".join(case["input_document"]["text"] for case in cases)
    for marker in (
        "Ausland",
        "Minderjährig",
        "Testament",
        "Höfeordnung",
        "Vorschenkung",
        "Erbschein",
        "Pflichtteil",
    ):
        assert marker in texts
    dossier = load("goldset/dossier-goldset-v1.0.0.yaml")
    assert {c["id"] for c in dossier["cases"]} == {c["id"] for c in cases}
    assert json.loads((ROOT / "compliance/deny-phrases.json").read_text())


@pytest.mark.parametrize(
    "template_id", ["pflichtteil_auskunft", "ausschlagung_vorbereitung", "beratung_vorbereitung"]
)
def test_actual_drafts_leave_unconfirmed_assertions_guarded(template_id, monkeypatch):
    from app.core import config

    monkeypatch.setattr(
        config,
        "_SETTINGS",
        config.Settings(_env_file=None, OPENROUTER_API_KEY="synthetic-offline-never-used"),
    )
    from app.services.document_generators import generate_document

    draft = generate_document(
        doc_type=template_id,
        frist_result=None,
        reconciliation=[],
        claims=[],
        module_id="erbrecht",
    )
    assert draft.document_type == template_id
    assert draft.rendered_text.count("[BITTE PRÜFEN") >= 3
    assert "Entwurf" in draft.rendered_text
    assert "{absender}" not in draft.rendered_text
    if template_id == "ausschlagung_vorbereitung":
        assert "keine Ausschlagungserklärung" in draft.rendered_text
        assert "E-Mail" in draft.rendered_text
    elif template_id == "pflichtteil_auskunft":
        assert "hemmt die Verjährung nicht" in draft.rendered_text
    else:
        assert "stellt keine Ansprüche fest" in draft.rendered_text
        assert "Es reicht nichts ein" in draft.rendered_text


def test_automatic_selection_never_assumes_the_inheritance_topic(monkeypatch):
    from datetime import date
    from types import SimpleNamespace

    from app.core import config

    monkeypatch.setattr(
        config,
        "_SETTINGS",
        config.Settings(_env_file=None, OPENROUTER_API_KEY="synthetic-offline-never-used"),
    )
    from app.services.document_generators import select_generator

    assert select_generator(None, module_id="erbrecht") == "beratung_vorbereitung"
    acquisition_deadline = SimpleNamespace(frist_typ="monat", frist_ende=date(2099, 1, 1))
    assert select_generator(acquisition_deadline, module_id="erbrecht") == "beratung_vorbereitung"


@pytest.mark.parametrize(
    ("case_id", "anchors"),
    [
        ("ERB-010", {"§2303 BGB", "§2314 BGB"}),
        ("ERB-011", {"§1924 BGB"}),
        ("ERB-012", {"§1 HöfeO"}),
        ("ERB-013", {"§14 ErbStG"}),
        ("ERB-014", {"§2353 BGB"}),
        ("ERB-015", {"§2332 BGB"}),
        ("ERB-019", {"§16 ErbStG", "§19 ErbStG"}),
    ],
)
def test_synthetic_scenarios_require_their_own_statutory_anchors(case_id, anchors):
    case = next(c for c in load("goldset/goldset-v0.3.0.yaml")["cases"] if c["id"] == case_id)
    citations = {c["norm"] for c in case["expected"]["citations"]}
    assert anchors <= citations


def test_embedded_goldset_calculation_blocks_exercise_intended_outcomes():
    from app.modules.content import import_module_file
    from app.modules.runtime import get_manifest

    calc = import_module_file(get_manifest("erbrecht"), "calculators")
    row = load("parameters/inheritance.yaml")["parameters"][0]
    params = {"inheritance_rules": {**row, "value": row["value_json"]}}
    results = {}
    for case in load("goldset/goldset-v0.3.0.yaml")["cases"]:
        text = case["input_document"]["text"]
        if calc.EVIDENCE_MARKER not in text:
            continue
        facts = {}
        assert calc.cross_check_extraction(facts, text) == [], case["id"]
        results[case["id"]] = calc.process_extraction(facts, params)[0]
    assert results["ERB-010"]["computed_values"]["amount_cents_exact"] == "2500000"
    assert results["ERB-011"]["computed_values"]["each_child_share"] == "1/2"
    assert results["ERB-012"]["status"] == "unavailable"
    assert "no_prior_gifts_confirmed" in results["ERB-013"]["commentary"]
    assert results["ERB-015"]["status"] == "unavailable"
    assert "§2332 BGB" in results["ERB-015"]["commentary"]
    assert "Hemmung" in results["ERB-015"]["commentary"]
    assert results["ERB-019"]["status"] == "provisional"
    assert results["ERB-019"]["computed_values"]["tax_cents"] == 350000


async def test_public_module_detail_exposes_supported_capabilities_and_alias():
    from app.api.routes.modules import get_module
    from app.db.session import engine
    from app.modules.runtime import request_modules

    try:
        detail = await get_module("erbrecht")
    finally:
        await engine.dispose()
    assert detail["legacy_aliases"] == ["schenkungsrecht"]
    assert detail["parameter_set"] == "0.3.0+2026-01-01"
    assert detail["scope"]["own_matter_only"] is True
    assert detail["intake_schema"]["properties"]["own_matter_confirmed"]["const"] is True
    for capability in (
        "deadlines",
        "calculators",
        "document_templates",
        "goldset",
        "dossier",
        "plain_language",
    ):
        assert detail["capabilities"][capability] is True
    assert request_modules(["schenkungsrecht"]) == ["erbrecht"]
    assert request_modules([]) == []
