"""Qualified §40 comparison arithmetic; never a sentence or limitation expiry."""

from __future__ import annotations

import json
from datetime import date
from fractions import Fraction
from typing import Any

from app.modules.sdk import Calculator, ParameterSource

EVIDENCE_MARKER = "CITIZEN_CRIMINAL_FACTS:"
_TYPES = {"day_fine_plausibility", "limitation_information"}
_CONFIRMATIONS = {
    "own_matter_confirmed",
    "applicability_confirmed",
    "current_regime_confirmed",
    "adult_general_criminal_law_confirmed",
    "income_basis_confirmed",
    "no_special_income_adjustments_confirmed",
    "comparison_only_confirmed",
}
_NUMBERS = {"year", "income_period_net_cents", "income_period_days", "imposed_daily_rate_cents"}
_KEYS = _CONFIRMATIONS | _NUMBERS | {"calculation_type"}


def _integer(value: Any, maximum: int = 10**15) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("Nichtnegative ganze Zahl im Rechenbereich erforderlich.")
    return value


def _confirm(f: dict[str, Any], *keys: str) -> None:
    for key in keys:
        if f.get(key) is not True:
            raise ValueError(f"{key}: ausdrückliche qualifizierte Bestätigung fehlt.")


def _validate(f: dict[str, Any]) -> None:
    if set(f) - _KEYS:
        raise ValueError("Unbekannte oder sensible Eingabefelder.")
    for key, value in f.items():
        if key in _CONFIRMATIONS and type(value) is not bool:
            raise ValueError("Bestätigungen müssen boolesch sein.")
        if key in _NUMBERS:
            _integer(value)
    if f.get("calculation_type") not in _TYPES:
        raise ValueError("Nicht unterstützte Berechnung.")


def process_extraction(
    extraction: dict[str, Any], param_overrides: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    kind = extraction.get("calculation_type")
    if kind in (None, "none"):
        return []
    values: dict[str, Any] = {"deterministic_result": None}
    status = "unavailable"
    try:
        _validate(extraction)
        _confirm(
            extraction,
            "own_matter_confirmed",
            "applicability_confirmed",
            "current_regime_confirmed",
        )
        if kind == "limitation_information":
            raise ValueError(
                "§§78–78c StGB: nur Information; Tatbeendigung, Strafdrohung, Sondertatbestände, "
                "Ruhen und Unterbrechungen müssen anhand der Akte anwaltlich geprüft werden. "
                "Keine Berechnung eines Verjährungseintritts oder Ablaufdatums."
            )
        _confirm(
            extraction,
            "adult_general_criminal_law_confirmed",
            "income_basis_confirmed",
            "no_special_income_adjustments_confirmed",
            "comparison_only_confirmed",
        )
        if extraction.get("year") != 2026:
            raise ValueError("Nur bestätigtes Parameterjahr 2026 unterstützt.")
        row = (param_overrides or {}).get("criminal_rules", {})
        p = row.get("value")
        if (
            row.get("error")
            or not isinstance(p, dict)
            or p.get("year") != 2026
            or not date.fromisoformat(str(row["valid_from"])) <= date(2026, 1, 1)
            or not date(2026, 12, 31) <= date.fromisoformat(str(row["valid_to"]))
        ):
            raise ValueError("Keine gültigen Parameter für 2026; keine Ersatzwerte.")
        days = _integer(extraction.get("income_period_days"), 366)
        if days < 1:
            raise ValueError("Bestätigter Einkommenszeitraum mit 1 bis 366 Tagen erforderlich.")
        average = Fraction(_integer(extraction.get("income_period_net_cents")), days)
        imposed = _integer(extraction.get("imposed_daily_rate_cents"))
        if imposed < 1:
            raise ValueError("Positiver dokumentierter Tagessatzbetrag erforderlich.")
        lower = _integer(p["daily_rate_minimum_cents"])
        upper = _integer(p["daily_rate_maximum_cents"])
        if lower < 1 or upper < lower:
            raise ValueError("Parameterbereich ungültig.")
        values = {
            "average_daily_net_cents_exact": str(average),
            # Arithmetic display only. §40 does not prescribe a monthly divisor
            # or this rounding rule; the exact fraction remains authoritative.
            "reference_daily_cents": (average.numerator * 2 + average.denominator)
            // (2 * average.denominator),
            "imposed_daily_rate_cents": imposed,
            "difference_cents_exact": str(imposed - average),
            "statutory_minimum_cents": lower,
            "statutory_maximum_cents": upper,
            "imposed_within_statutory_range": lower <= imposed <= upper,
        }
        status = "provisional"
        values["deterministic_result"] = {
            "status": status,
            "review_status": "proposed",
            "calculation_type": kind,
            "parameter_valid_from": str(row["valid_from"]),
            "parameter_valid_to": str(row["valid_to"]),
            **values,
        }
        detail = (
            "Vorgeschlagene Parameter; anwaltliche Prüfung ausstehend. Nur bedingter "
            "arithmetischer Vergleich des bestätigten Nettoeinkommens im ausdrücklich "
            "angegebenen Zeitraum. Kein gesetzlicher Monatsdivisor, kein verbindlicher "
            "Tagessatz, keine Strafprognose und keine Gesamtgeldstrafe. "
            "Persönliche/wirtschaftliche "
            "Verhältnisse, mögliche Einkünfte und unerlässliches Existenzminimum sind gerichtlich "
            "zu prüfen (§40 Abs.2–3 StGB); Rundung nur zur Anzeige, exakter Bruch bleibt angegeben."
        )
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError) as exc:
        detail = str(exc)
    detail = "Holen Sie unverzüglich Rat bei Strafverteidigung oder Opferberatung. " + detail
    values["computation_detail"] = detail
    return [
        {
            "label": str(kind),
            "status": status,
            "document_values": {"extracted_numbers": {}, "authority_calculation": ""},
            "computed_values": values,
            "correct_calculation": "",
            "discrepancy_found": False,
            "discrepancy_amount_eur": 0,
            "discrepancy_direction": "keine",
            "relevant_rule": "§40 Abs.2–3 StGB"
            if kind == "day_fine_plausibility"
            else "§§78–78c StGB",
            "commentary": detail,
        }
    ]


async def load_parameters(
    extraction: dict[str, Any], source: ParameterSource
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    if extraction.get("calculation_type") not in _TYPES:
        return {}, None
    if type(extraction.get("year")) is not int or extraction["year"] != 2026:
        return {}, {"missing_input": "supported_year", "parameter_versions": []}
    row = await source.json("criminal_rules", date(2026, 1, 1))
    return {"criminal_rules": row}, {
        "year": 2026,
        "parameter_versions": [f'criminal_rules@{row.get("valid_from")}'],
        "parameters": {
            "criminal_rules": {k: str(v) if isinstance(v, date) else v for k, v in row.items()}
        },
    }


def summarise_extraction(extraction: dict[str, Any]) -> dict[str, Any]:
    kind = extraction.get("calculation_type")
    return {"calculation_type": kind} if kind in _TYPES else {}


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Doppelte JSON-Felder.")
        result[key] = value
    return result


def cross_check_extraction(extraction: dict[str, Any], document: str) -> list[str]:
    extraction.clear()
    extraction["calculation_type"] = "day_fine_plausibility"
    try:
        if document.count(EVIDENCE_MARKER) != 1:
            raise ValueError("Eindeutiger Block fehlt.")
        facts, _ = json.JSONDecoder(object_pairs_hook=_pairs).raw_decode(
            document.split(EVIDENCE_MARKER, 1)[1].lstrip()
        )
        if not isinstance(facts, dict):
            raise ValueError("Objekt erforderlich.")
        _validate(facts)
        _confirm(facts, "own_matter_confirmed")
        extraction.clear()
        extraction.update(facts)
        return []
    except (ValueError, TypeError, KeyError):
        return [
            "Qualifizierter CITIZEN_CRIMINAL_FACTS:-Block fehlt oder ungültig; "
            "keine Modellbestätigungen übernehmen."
        ]


CRIMINAL_CALCULATOR = Calculator(
    id="criminal_checks",
    extraction_prompt="Nur ausdrücklichen CITIZEN_CRIMINAL_FACTS:-JSON-Block übernehmen. "
    "Keine Bestätigung selbst erschließen. "
    "calculation_type day_fine_plausibility|limitation_information; "
    "year 2026. Beträge ganze Cent; income_period_days ausdrücklich bestätigt, "
    "kein angenommener Monatsdivisor.",
    explanation_prompt="Zuerst an Verteidigung oder Opferberatung verweisen. "
    "Nur deterministische Ergebnisse "
    "erklären, unavailable offenlassen. Keine Strafprognose, Gesamtstrafe oder Verjährungsdatum. "
    "JSON: enriched_calculations (index, commentary), "
    "overall_assessment (summary, recommended_action).",
    load_parameters=load_parameters,
    process=process_extraction,
    summarise_extraction=summarise_extraction,
    cross_check=cross_check_extraction,
    referral_hint="Holen Sie unverzüglich Rat bei Strafverteidigung oder Opferberatung; "
    "persönliche Verhältnisse und Akte prüfen lassen.",
)
CALCULATORS = (CRIMINAL_CALCULATOR,)
