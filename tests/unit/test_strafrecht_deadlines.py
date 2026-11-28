"""Confirmed criminal procedural clocks stay distinct and fail closed."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.fristen.evaluator import FristInput, evaluate_spec
from app.fristen.specs import find_spec, load_specs


def specs():
    return load_specs(Path("modules/strafrecht/fristen.yaml"))


def facts(spec, day):
    values = dict(
        bescheid_datum=date(2000, 1, 1),
        document_type=spec.applies_when["document_type"],
        bundesland="NW",
        feiertagskalender_bestaetigt=True,
        qualifikationen={k: True for k in spec.requires_confirmed},
    )
    if spec.trigger == "zustellung":
        values.update(zustellung_tatsaechlich=day, zustellungsart="inland")
    elif spec.trigger == "ereignis":
        values["ereignis_datum"] = day
    else:
        values["zugang_tatsaechlich"] = day
    return FristInput(**values)


@pytest.mark.parametrize(
    "rule,start,end",
    [
        ("st_einspruch", date(2026, 12, 11), date(2026, 12, 28)),
        ("st_berufung_verkuendung", date(2026, 12, 18), date(2026, 12, 28)),
        ("st_revision_verkuendung", date(2026, 12, 18), date(2026, 12, 28)),
        ("st_berufung_zustellung", date(2026, 12, 18), date(2026, 12, 28)),
        ("st_revision_zustellung", date(2026, 12, 18), date(2026, 12, 28)),
        ("st_beschwerde_einstellung", date(2026, 1, 2), date(2026, 1, 16)),
        ("st_klageerzwingung", date(2026, 1, 31), date(2026, 3, 2)),
    ],
)
def test_distinct_qualified_clocks(rule, start, end):
    spec = find_spec(specs(), rule)
    assert spec.severity == "critical"
    assert evaluate_spec(spec, facts(spec, start)).frist_ende == end


def test_calendar_local_holiday():
    spec = find_spec(specs(), "st_einspruch")
    given = facts(spec, date(2026, 1, 2))
    assert evaluate_spec(
        spec, replace(given, feiertage_zusaetzlich=(date(2026, 1, 16),))
    ).frist_ende == date(2026, 1, 19)


@pytest.mark.parametrize("index", range(7))
def test_no_fallback_for_missing_trigger_or_qualification(index):
    spec = specs()[index]
    given = facts(spec, date(2026, 1, 2))
    for key in spec.requires_confirmed:
        q = dict(given.qualifikationen)
        q.pop(key)
        with pytest.raises(ValueError):
            evaluate_spec(spec, replace(given, qualifikationen=q))
    for key in spec.excludes_confirmed:
        with pytest.raises(ValueError):
            evaluate_spec(
                spec, replace(given, qualifikationen={**given.qualifikationen, key: True})
            )
    with pytest.raises(ValueError):
        evaluate_spec(spec, replace(given, feiertagskalender_bestaetigt=False))
    with pytest.raises(ValueError):
        evaluate_spec(
            spec,
            replace(
                given, zustellung_tatsaechlich=None, ereignis_datum=None, zugang_tatsaechlich=None
            ),
        )


def test_dossier_never_borrows_document_date():
    from app.dossier.deadlines import ModuleSpecs, compute_deadlines

    section = compute_deadlines(
        [ModuleSpecs("strafrecht", tuple(specs()))],
        {"bescheid_datum": "2026-01-01", "document_type": "urteil"},
        [],
    )
    assert all(item["frist_ende"] is None for item in section["items"])
