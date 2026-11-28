"""Synthetic §40 comparison arithmetic; no model-created confirmations or sentence."""

import importlib.util
import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def module():
    spec = importlib.util.spec_from_file_location(
        "criminal_calc", ROOT / "modules/strafrecht/calculators.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parameters():
    row = yaml.safe_load((ROOT / "modules/strafrecht/parameters/criminal.yaml").read_text())[
        "parameters"
    ][0]
    return {"criminal_rules": {**row, "value": row["value_json"]}}


def facts(**changes):
    f = dict(
        calculation_type="day_fine_plausibility",
        year=2026,
        own_matter_confirmed=True,
        applicability_confirmed=True,
        current_regime_confirmed=True,
        adult_general_criminal_law_confirmed=True,
        income_basis_confirmed=True,
        no_special_income_adjustments_confirmed=True,
        comparison_only_confirmed=True,
        income_period_net_cents=180001,
        income_period_days=30,
        imposed_daily_rate_cents=6000,
    )
    f.update(changes)
    return f


def run(**changes):
    return module().process_extraction(facts(**changes), parameters())[0]


def test_exact_conditional_income_comparison():
    row = run()
    assert row["status"] == "provisional"
    result = row["computed_values"]["deterministic_result"]
    assert result["average_daily_net_cents_exact"] == "180001/30"
    assert result["reference_daily_cents"] == 6000
    assert result["difference_cents_exact"] == "-1/30"
    assert result["imposed_within_statutory_range"] is True
    assert "total_fine_cents" not in result
    assert "expiry_date" not in result


@pytest.mark.parametrize(
    "imposed,within", [(99, False), (100, True), (3000000, True), (3000001, False)]
)
def test_statutory_daily_rate_boundaries(imposed, within):
    assert (
        run(imposed_daily_rate_cents=imposed)["computed_values"]["imposed_within_statutory_range"]
        is within
    )


def test_zero_income_does_not_impose_minimum_or_predict_sentence():
    values = run(income_period_net_cents=0)["computed_values"]
    assert values["reference_daily_cents"] == 0
    assert values["statutory_minimum_cents"] == 100


@pytest.mark.parametrize(
    "change",
    [
        {"year": 2025},
        {"year": True},
        {"income_period_days": 0},
        {"income_period_days": 367},
        {"income_period_net_cents": -1},
        {"income_period_net_cents": True},
        {"imposed_daily_rate_cents": 0},
        {"income_basis_confirmed": False},
        {"adult_general_criminal_law_confirmed": False},
        {"comparison_only_confirmed": False},
        {"no_special_income_adjustments_confirmed": False},
        {"secret": "sensitive"},
        {"calculation_type": "predicted_sentence"},
    ],
)
def test_unsupported_inputs_refuse_result(change):
    assert run(**change)["status"] == "unavailable"
    assert run(**change)["computed_values"]["deterministic_result"] is None


def test_missing_parameter_and_out_of_period_never_borrow_values():
    mod = module()
    assert mod.process_extraction(facts(), {})[0]["status"] == "unavailable"
    p = parameters()
    p["criminal_rules"]["valid_to"] = "2025-12-31"
    assert mod.process_extraction(facts(), p)[0]["status"] == "unavailable"


def test_limitation_information_never_returns_expiry():
    row = run(calculation_type="limitation_information")
    assert row["status"] == "unavailable"
    assert row["computed_values"]["deterministic_result"] is None
    assert "§§78" in row["commentary"]


def test_only_explicit_unique_facts_block_can_confirm():
    mod = module()
    f = facts()
    assert mod.cross_check_extraction(f, "No confirmed facts")
    assert mod.process_extraction(f, parameters())[0]["status"] == "unavailable"
    original = facts()
    assert mod.cross_check_extraction(f, mod.EVIDENCE_MARKER + json.dumps(original)) == []
    assert f == original
    for doc in [
        mod.EVIDENCE_MARKER + '{"own_matter_confirmed":true,"own_matter_confirmed":true}',
        mod.EVIDENCE_MARKER + json.dumps(original) + mod.EVIDENCE_MARKER + json.dumps(original),
    ]:
        assert mod.cross_check_extraction(f, doc)
        assert mod.process_extraction(f, parameters())[0]["status"] == "unavailable"


async def test_parameter_loading_records_exact_version():
    class Source:
        async def json(self, key, day):
            assert key == "criminal_rules"
            assert day.isoformat() == "2026-01-01"
            return parameters()[key]

    _, provenance = await module().load_parameters(facts(), Source())
    assert provenance["parameter_versions"] == ["criminal_rules@2026-01-01"]


@pytest.mark.parametrize(
    "change",
    [{}, {"calculation_type": "limitation_information"}, {"income_basis_confirmed": False}],
)
def test_every_result_begins_with_urgent_referral(change):
    row = run(**change)
    assert row["commentary"].startswith(
        "Holen Sie unverzüglich Rat bei Strafverteidigung oder Opferberatung."
    )
    assert row["computed_values"]["computation_detail"] == row["commentary"]
