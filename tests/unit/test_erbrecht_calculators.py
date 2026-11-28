"""Synthetic exact arithmetic and explicit-input boundaries."""

import importlib.util
import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def module():
    spec = importlib.util.spec_from_file_location(
        "inheritance_calc", ROOT / "modules/erbrecht/calculators.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parameters():
    row = yaml.safe_load((ROOT / "modules/erbrecht/parameters/inheritance.yaml").read_text())[
        "parameters"
    ][0]
    return {"inheritance_rules": {**row, "value": row["value_json"]}}


def facts(**changes):
    return dict(
        own_matter_confirmed=True,
        applicability_confirmed=True,
        current_regime_confirmed=True,
        calculation_type="statutory_shares",
        year=2026,
        domestic_standard_succession_confirmed=True,
        no_displacing_disposition_confirmed=True,
        family_structure_confirmed=True,
        all_children_living_confirmed=True,
        children=3,
        marital_regime="zugewinngemeinschaft",
        spouse=True,
        **changes,
    )


def run(**changes):
    f = facts()
    f.update(changes)
    return module().process_extraction(f, parameters())[0]


def test_exact_shares():
    values = run()["computed_values"]
    assert values["spouse_share"] == "1/2"
    assert values["each_child_share"] == "1/6"


@pytest.mark.parametrize(("children", "spouse_share"), [(1, "1/2"), (2, "1/3"), (3, "1/4")])
def test_separation(children, spouse_share):
    assert (
        run(children=children, marital_regime="guetertrennung")["computed_values"]["spouse_share"]
        == spouse_share
    )


def test_conditional_compulsory_share():
    r = run(
        calculation_type="compulsory_share",
        claimant="child",
        net_estate_cents=10001,
        net_estate_confirmed=True,
        conditional_basis_confirmed=True,
        spouse_inherits_confirmed=True,
    )
    assert r["computed_values"]["compulsory_share"] == "1/12"
    assert r["computed_values"]["amount_cents_exact"] == "10001/12"


@pytest.mark.parametrize(
    "change",
    [
        {"children": 0},
        {"children": True},
        {"spouse": False, "marital_regime": "zugewinngemeinschaft"},
        {"marital_regime": "guetergemeinschaft"},
        {"year": 2025},
        {"family_structure_confirmed": False},
        {"secret": "x"},
    ],
)
def test_refusal(change):
    assert run(**change)["status"] == "unavailable"


def test_never_trust_llm():
    mod = module()
    f = facts()
    assert mod.cross_check_extraction(f, "no confirmed block")
    assert run_with(mod, f)["status"] == "unavailable"
    original = facts()
    assert mod.cross_check_extraction(f, mod.EVIDENCE_MARKER + json.dumps(original)) == []
    assert f == original


def run_with(mod, f):
    return mod.process_extraction(f, parameters())[0]


def tax(**changes):
    f = {
        "own_matter_confirmed": True,
        "applicability_confirmed": True,
        "current_regime_confirmed": True,
        "calculation_type": "inheritance_tax",
        "year": 2026,
        "relationship": "child",
        "acquisition": "inheritance",
        "taxable_basis_confirmed": True,
        "unlimited_tax_liability_confirmed": True,
        "no_prior_gifts_confirmed": True,
        "no_special_assets_or_exemptions_confirmed": True,
        "tax_class_confirmed": True,
        "no_foreign_tax_nexus_confirmed": True,
        "net_acquisition_cents": 407509999,
    }
    f.update(changes)
    return run_with(module(), f)


def test_allowance_rounding_and_relief():
    # Child allowance 400,000; taxable amount rounds DOWN to full 100 EUR.
    r = tax(net_acquisition_cents=47509999)["computed_values"]
    assert r["taxable_cents"] == 7500000
    assert r["tax_cents"] == 525000
    # 75,100: nominal 11%; hardship cap 5,250 + half the 100 excess = 5,300.
    assert tax(net_acquisition_cents=47510000)["computed_values"]["tax_cents"] == 530000


@pytest.mark.parametrize(
    "change",
    [
        {"no_prior_gifts_confirmed": False},
        {"relationship": "grandchild"},
        {"acquisition": "gift", "relationship": "parent"},
        {"net_acquisition_cents": True},
    ],
)
def test_tax_refusal(change):
    assert tax(**change)["status"] == "unavailable"


def test_limitation_refused_separately():
    for regime in ["ordinary", "donee"]:
        r = run(calculation_type="limitation", limitation_regime=regime)
        assert r["status"] == "unavailable"
        assert "2332" in r["commentary"]


@pytest.mark.parametrize(
    ("relation", "allowance", "rates"),
    [
        ("child", 400000, [7, 11, 15, 19, 23, 27, 30]),
        ("sibling", 20000, [15, 20, 25, 30, 35, 40, 43]),
        ("class_iii_other", 20000, [30, 30, 30, 30, 50, 50, 50]),
    ],
)
def test_all_statutory_band_endpoints(relation, allowance, rates):
    # At a band endpoint the current-band nominal amount is fully payable.
    for base, rate in zip(
        [75000, 300000, 600000, 6000000, 13000000, 26000000, 30000000], rates, strict=True
    ):
        assert (
            tax(relationship=relation, net_acquisition_cents=(base + allowance) * 100)[
                "computed_values"
            ]["tax_cents"]
            == base * rate
        )


def test_no_spouse_and_parameter_refusal():
    assert run(spouse=False, marital_regime="none")["computed_values"]["each_child_share"] == "1/3"
    assert module().process_extraction(facts(), {})[0]["status"] == "unavailable"
    p = parameters()
    p["inheritance_rules"]["valid_to"] = "2025-12-31"
    assert module().process_extraction(facts(), p)[0]["status"] == "unavailable"


def test_duplicate_blocks_and_fields_refused():
    m = module()
    for doc in [
        m.EVIDENCE_MARKER + '{"own_matter_confirmed":true,"own_matter_confirmed":true}',
        m.EVIDENCE_MARKER + json.dumps(facts()) + m.EVIDENCE_MARKER,
    ]:
        f = facts()
        assert m.cross_check_extraction(f, doc)
        assert m.process_extraction(f, parameters())[0]["status"] == "unavailable"


async def test_loader_provenance_and_minimised_summary():
    class Source:
        async def json(self, key, as_of):
            assert key == "inheritance_rules"
            assert as_of.isoformat() == "2026-01-01"
            return parameters()[key]

    m = module()
    loaded, snapshot = await m.load_parameters(facts(), Source())
    assert loaded["inheritance_rules"]["value"]["year"] == 2026
    assert snapshot["parameter_versions"] == ["inheritance_rules@2026-01-01"]
    assert "net_estate_cents" not in m.summarise_extraction(
        {"net_estate_cents": 123, "calculation_type": "compulsory_share"}
    )


@pytest.mark.parametrize(
    "confirmation",
    [
        "taxable_basis_confirmed",
        "unlimited_tax_liability_confirmed",
        "no_prior_gifts_confirmed",
        "no_special_assets_or_exemptions_confirmed",
        "tax_class_confirmed",
        "no_foreign_tax_nexus_confirmed",
    ],
)
def test_each_tax_qualification_must_be_explicit(confirmation):
    assert tax(**{confirmation: False})["status"] == "unavailable"
    assert tax(**{confirmation: None})["status"] == "unavailable"


def test_spouse_compulsory_community_and_uncertain_child_basis_refused():
    f = {
        "calculation_type": "compulsory_share",
        "net_estate_confirmed": True,
        "conditional_basis_confirmed": True,
        "net_estate_cents": 10000,
    }
    assert run(**f, claimant="spouse")["status"] == "unavailable"
    assert run(**f, claimant="child")["status"] == "unavailable"


def test_schema_requires_own_matter_and_exposes_foreign_nexus_confirmation():
    import jsonschema

    schema = yaml.safe_load((ROOT / "modules/erbrecht/intake-schema.yaml").read_text())
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"own_matter_confirmed": False}, schema)
    assert schema["properties"]["no_foreign_tax_nexus_confirmed"]["type"] == "boolean"
    assert run(own_matter_confirmed=False)["status"] == "unavailable"


def test_threshold_relief_above_thirty_percent_uses_three_quarters():
    # Class III jumps from 30% to 50% above EUR6m: EUR1.8m plus 75% of EUR100.
    result = tax(relationship="class_iii_other", net_acquisition_cents=(6000100 + 20000) * 100)[
        "computed_values"
    ]
    assert result["nominal_tax_cents"] == 300005000
    assert result["tax_cents"] == 180007500
