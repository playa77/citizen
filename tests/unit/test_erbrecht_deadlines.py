"""Synthetic inheritance knowledge dates never inherit death/document dates."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.fristen.evaluator import FristInput, evaluate_spec
from app.fristen.rollover import get_rollover
from app.fristen.specs import load_specs


def specs():
    return load_specs(Path("modules/erbrecht/fristen.yaml"))


def facts(spec, start):
    return FristInput(
        bescheid_datum=date(2000, 1, 1),
        kenntnis_datum=start,
        document_type=spec.applies_when["document_type"],
        bundesland="NW",
        feiertagskalender_bestaetigt=True,
        qualifikationen={k: True for k in spec.requires_confirmed},
    )


def test_bgb_193_uses_civil_calendar():
    assert get_rollover("bgb_193")(date(2026, 10, 3), "NW") == date(2026, 10, 5)


@pytest.mark.parametrize(
    "index,start,expected",
    [
        (0, date(2026, 1, 1), date(2026, 2, 12)),
        (0, date(2026, 1, 3), date(2026, 2, 16)),
        (1, date(2023, 8, 31), date(2024, 2, 29)),
        (1, date(2026, 7, 31), date(2027, 2, 1)),
        (2, date(2026, 1, 31), date(2026, 4, 30)),
    ],
)
def test_qualified_knowledge_periods(index, start, expected):
    spec = specs()[index]
    assert evaluate_spec(spec, facts(spec, start)).frist_ende == expected


def test_confirmed_local_holiday_and_state_holiday():
    spec = specs()[0]
    given = facts(spec, date(2026, 1, 1))
    assert evaluate_spec(
        spec, replace(given, feiertage_zusaetzlich=(date(2026, 2, 12),))
    ).frist_ende == date(2026, 2, 13)
    assert evaluate_spec(spec, facts(spec, date(2026, 4, 23))).frist_ende == date(2026, 6, 5)


@pytest.mark.parametrize("index", [0, 1, 2])
def test_missing_or_excluded_facts_never_yield_date(index):
    spec = specs()[index]
    given = facts(spec, date(2026, 1, 1))
    for changes in [{"kenntnis_datum": None}, {"feiertagskalender_bestaetigt": False}]:
        with pytest.raises(ValueError):
            evaluate_spec(spec, replace(given, **changes))
    for key in spec.requires_confirmed:
        q = dict(given.qualifikationen)
        q.pop(key)
        with pytest.raises(ValueError):
            evaluate_spec(spec, replace(given, qualifikationen=q))
    for key in spec.excludes_confirmed:
        with pytest.raises(ValueError):
            evaluate_spec(
                spec, replace(given, qualifikationen=dict(given.qualifikationen, **{key: True}))
            )


def test_dossier_does_not_replace_knowledge_with_document_date():
    from app.dossier.deadlines import ModuleSpecs, compute_deadlines

    section = compute_deadlines(
        [ModuleSpecs("erbrecht", tuple(specs()))],
        {"bescheid_datum": "2026-01-01", "document_type": "ausschlagung"},
        [],
    )
    assert all(item["frist_ende"] is None for item in section["items"])


def test_dossier_confirmed_knowledge_and_exclusion():
    from app.dossier.deadlines import ModuleSpecs, compute_deadlines

    spec = specs()[0]
    given = facts(spec, date(2026, 1, 1))
    raw = {
        key: value.isoformat() if isinstance(value, date) else value
        for key, value in vars(given).items()
    }
    section = compute_deadlines([ModuleSpecs("erbrecht", (spec,))], raw, [])
    assert section["items"][0]["frist_ende"] == "2026-02-12"
    raw["qualifikationen"] = dict(given.qualifikationen, erbrecht_hemmung=True)
    section = compute_deadlines([ModuleSpecs("erbrecht", (spec,))], raw, [])
    assert section["items"][0]["frist_ende"] is None
