"""Workday rollover library (WP-92; ARCHITECTURE.md § 3.5).

Each entry maps a candidate deadline date to the legally effective date
when the deadline falls on a non-workday. Ids are the ones named in module
spec files (``rollover: …``). As with the fiction library, unimplemented
ids raise ``NotImplementedError`` — never silently guess an offset.
StPO §43 uses the current statewide calendar; confirmed local holidays are
passed separately by the evaluator. D-076 records the WP-134 extension.

AO § 108 Abs. 3 includes Saturdays, Sundays and public holidays; it uses
our current civil calendar, with confirmed local holidays supplied by the evaluator.
"""

# Semantic Version: 0.3.0 | 2026-11-28 — BGB §193 civil rollover.

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from app.fristen.calendar import next_workday, non_workday_name, weekday_name
from app.fristen.civil_calendar import civil_next_workday

#: Callable signature shared by every rollover entry.
Roller = Callable[[date, str], date]

#: Human-readable legal basis per rollover id, used in explanations.
ROLLER_LABELS: dict[str, str] = {
    "ao_108": "§ 108 Abs. 3 AO",
    "sgg_64_3": "§ 64 Abs. 3 SGG",
    "zpo_222": "§ 222 Abs. 2 ZPO",
    "bgb_193": "§ 193 BGB",
    "stpo_43": "§ 43 Abs. 2 StPO",
    "famfg_16": "§ 16 Abs. 2 FamFG; § 222 Abs. 2 ZPO",
    "vwgo_57": "§ 57 Abs. 2 VwGO; § 222 Abs. 2 ZPO",
}

_ROLLERS: dict[str, Roller] = {
    "ao_108": civil_next_workday,
    "bgb_193": civil_next_workday,
    "sgg_64_3": next_workday,
    "zpo_222": next_workday,
    "stpo_43": civil_next_workday,
    "famfg_16": civil_next_workday,
    "vwgo_57": civil_next_workday,
}


def get_rollover(rollover_id: str) -> Roller:
    """Return the rollover callable ``(candidate, bundesland) -> date``.

    Raises ``NotImplementedError`` for ids declared in a spec but not yet
    implemented in the core library.
    """
    roller = _ROLLERS.get(rollover_id)
    if roller is None:
        raise NotImplementedError(
            f"Rollover {rollover_id!r} is declared but not implemented in the "
            f"Fristen core library (implemented: {sorted(_ROLLERS)}); implement "
            "it together with the module that needs it, with golden date tests."
        )
    return roller


def rollover_explanation(rollover_id: str, raw_ende: date, effective: date) -> str:
    """Explanation text for a rollover that was applied."""
    return (
        f"{raw_ende.strftime('%d.%m.%Y')} ist ein {non_workday_name(raw_ende)}"
        f" → Verschiebung auf {effective.strftime('%d.%m.%Y')} "
        f"({weekday_name(effective)}, {ROLLER_LABELS.get(rollover_id, rollover_id)})"
    )
