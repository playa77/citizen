"""Qualified domestic living-child subset; proposed arithmetic, never entitlement."""

from __future__ import annotations

import json
from datetime import date
from fractions import Fraction
from typing import Any

from app.modules.sdk import Calculator, ParameterSource

EVIDENCE_MARKER = "CITIZEN_INHERITANCE_FACTS:"
_TYPES = {"statutory_shares", "compulsory_share", "inheritance_tax", "limitation"}
_CONFIRMATIONS = {
    "own_matter_confirmed",
    "applicability_confirmed",
    "current_regime_confirmed",
    "domestic_standard_succession_confirmed",
    "no_displacing_disposition_confirmed",
    "family_structure_confirmed",
    "all_children_living_confirmed",
    "net_estate_confirmed",
    "conditional_basis_confirmed",
    "taxable_basis_confirmed",
    "unlimited_tax_liability_confirmed",
    "no_prior_gifts_confirmed",
    "no_special_assets_or_exemptions_confirmed",
    "tax_class_confirmed",
    "spouse_inherits_confirmed",
    "no_foreign_tax_nexus_confirmed",
}
_ENUMS = {
    "calculation_type": _TYPES,
    "marital_regime": {"none", "zugewinngemeinschaft", "guetertrennung"},
    "claimant": {"child", "spouse"},
    "relationship": {"spouse", "child", "parent", "sibling", "class_iii_other"},
    "acquisition": {"inheritance", "gift"},
    "limitation_regime": {"ordinary", "donee"},
}
_KEYS = (
    _CONFIRMATIONS
    | set(_ENUMS)
    | {"year", "children", "spouse", "net_estate_cents", "net_acquisition_cents"}
)


def _integer(value: Any, maximum: int = 10**15) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("Nichtnegative ganze Zahl im Rechenbereich erforderlich.")
    return value


def _confirm(f: dict[str, Any], *keys: str) -> None:
    for key in keys:
        if f.get(key) is not True:
            raise ValueError(f"{key}: ausdrückliche Bestätigung fehlt.")


def _validate(f: dict[str, Any]) -> None:
    if set(f) - _KEYS:
        raise ValueError("Unbekannte oder sensible Eingabefelder.")
    for key, value in f.items():
        if key in _CONFIRMATIONS | {"spouse"} and type(value) is not bool:
            raise ValueError("Bestätigungen müssen boolesch sein.")
        if key in _ENUMS and (not isinstance(value, str) or value not in _ENUMS[key]):
            raise ValueError(f"{key}: nicht unterstütztes Regime.")
        if key in {"year", "children", "net_estate_cents", "net_acquisition_cents"}:
            _integer(value)


def _shares(f: dict[str, Any], p: dict[str, Any]) -> tuple[Fraction, Fraction]:
    _confirm(
        f,
        "domestic_standard_succession_confirmed",
        "family_structure_confirmed",
        "all_children_living_confirmed",
    )
    if f.get("calculation_type") == "statutory_shares":
        _confirm(f, "no_displacing_disposition_confirmed")
    n = _integer(f.get("children"), 100)
    if n < 1 or type(f.get("spouse")) is not bool:
        raise ValueError("Nur mindestens ein lebendes Kind; alle Kinder lebend, keine Vertretung.")
    regime = f["marital_regime"]
    if f["spouse"]:
        if regime == "none":
            raise ValueError("Ehegatte und Güterstand widersprüchlich.")
        spouse = (
            Fraction(p["spouse_community"])
            if regime == "zugewinngemeinschaft"
            else Fraction(1, n + 1)
            if n <= 2
            else Fraction(p["spouse_separation"])
        )
    else:
        if regime != "none":
            raise ValueError("Ohne Ehegatten muss Güterstand none bestätigt sein.")
        spouse = Fraction(0)
    return spouse, (1 - spouse) / n


def _tax(f: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
    _confirm(
        f,
        "taxable_basis_confirmed",
        "unlimited_tax_liability_confirmed",
        "no_prior_gifts_confirmed",
        "no_special_assets_or_exemptions_confirmed",
        "tax_class_confirmed",
        "no_foreign_tax_nexus_confirmed",
    )
    relation, acquisition = f["relationship"], f["acquisition"]
    # Parent gifts have a different class/allowance; not silently treated as inheritance.
    if relation == "parent" and acquisition != "inheritance":
        raise ValueError("Eltern-Schenkung nicht unterstützt.")
    cls = p["classes"][relation]
    allowance = p["allowances_eur"][relation] * 100
    base = max(0, _integer(f.get("net_acquisition_cents")) - allowance)
    quantum = p["rounding_eur"] * 100
    base = base // quantum * quantum
    previous_limit = previous_rate = 0
    for limit, rates in p["bands"]:
        rate = rates[cls - 1]
        if limit is None or base <= limit * 100:
            nominal = Fraction(base * rate, 100)
            # §19(3): only half the excess funds a jump up to 30%, three quarters above.
            cap = Fraction(previous_limit * 100 * previous_rate, 100) + Fraction(
                (base - previous_limit * 100) * (1 if rate <= 30 else 3),
                2 if rate <= 30 else 4,
            )
            tax = min(nominal, cap) if previous_limit else nominal
            return {
                "tax_class": cls,
                "allowance_cents": allowance,
                "taxable_cents": base,
                "tax_cents": int(tax),
                "nominal_tax_cents": int(nominal),
            }
        previous_limit, previous_rate = limit, rate
    raise ValueError("Steuertarif fehlt.")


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
        row = (param_overrides or {}).get("inheritance_rules", {})
        p = row.get("value")
        if row.get("error") or not isinstance(p, dict):
            raise ValueError("Gültige versionierte Parameter fehlen; keine Ersatzwerte.")
        year = extraction.get("year")
        if type(year) is not int or year != p["year"]:
            raise ValueError("Nur verifizierter Rechtsstand 2026 unterstützt.")
        if (
            not date.fromisoformat(str(row["valid_from"]))
            <= date(year, 1, 1)
            <= date.fromisoformat(str(row["valid_to"]))
        ):
            raise ValueError("Parameterzeitraum passt nicht zum Jahr.")
        if kind == "limitation":
            raise ValueError(
                "Ordentlicher Pflichtteil (§§195,199 BGB) und Anspruch gegen Beschenkte "
                "(§2332 BGB) getrennt prüfen. Keine Verjährungsdaten: Kenntnis, "
                "Höchstfristen, Hemmung und Neubeginn bedürfen individueller Prüfung. Ein"
                " Auskunftsersuchen hemmt die Verjährung nicht automatisch."
            )
        if kind in {"statutory_shares", "compulsory_share"}:
            spouse, child = _shares(extraction, p)
            values.update(spouse_share=str(spouse), each_child_share=str(child))
            scope = (
                "Nur inländische gesetzliche Erbfolge mit lebenden Kindern; keine "
                "Vertretung, streitige Stellung, ausländisches Recht oder "
                "Höfeordnung. Kein Erb- oder Pflichtteilsanspruch festgestellt."
            )
            if kind == "compulsory_share":
                _confirm(extraction, "net_estate_confirmed", "conditional_basis_confirmed")
                claimant = extraction["claimant"]
                if claimant == "spouse" and not extraction["spouse"]:
                    raise ValueError("Kein Ehegatte bestätigt.")
                # A disinherited Zugewinn spouse may instead fall under §1371(2).
                if claimant == "spouse" and extraction["marital_regime"] == "zugewinngemeinschaft":
                    raise ValueError(
                        "Ehegattenpflichtteil bei Zugewinn (§1371 Abs.2) nicht unterstützt."
                    )
                if extraction["spouse"] and extraction["marital_regime"] == "zugewinngemeinschaft":
                    _confirm(extraction, "spouse_inherits_confirmed")
                share = (child if claimant == "child" else spouse) * Fraction(
                    p["compulsory_factor"]
                )
                amount = share * _integer(extraction.get("net_estate_cents"))
                values.update(compulsory_share=str(share), amount_cents_exact=str(amount))
                scope += (
                    " Nur hypothetische gesetzliche Halbquote ohne Verfügungswirkung auf "
                    "bestätigten Nettonachlass; keine "
                    "Ergänzung, Anrechnung, Ausgleichung oder Berechtigungsentscheidung; "
                    "Centbruchteile bleiben exakt."
                )
        elif kind == "inheritance_tax":
            values.update(_tax(extraction, p))
            scope = (
                "Nur ErbStG §§10,15,16,19: bestätigter steuerlicher Nettoerwerb vor "
                "persönlichem Freibetrag, unbeschränkte Steuerpflicht, keine Vorerwerbe, "
                "Sondervermögen oder weiteren Befreiungen/Abzüge. Kinderfreibetrag nur "
                "Kind/Stiefkind, Eltern nur Erwerb von Todes wegen. Keine Bewertung oder "
                "Steuerfestsetzung; Rundung auf volle 100 EUR abwärts und Härteausgleich "
                "berücksichtigt."
            )
        else:
            raise ValueError("Nicht unterstützte Berechnung.")
        status = "provisional"
        values["scope"] = scope
        values["deterministic_result"] = {
            "status": status,
            "review_status": "proposed",
            "calculation_type": kind,
            "year": year,
            **values,
        }
        detail = "Menschliche Prüfung ausstehend. " + scope
    except (ValueError, TypeError, KeyError, ArithmeticError, AttributeError) as exc:
        detail = str(exc)
        values = {"deterministic_result": None}
    values["computation_detail"] = detail
    return [
        {
            "label": str(kind),
            "status": status,
            "document_values": {"extracted_numbers": {}, "authority_calculation": ""},
            "computed_values": values,
            "correct_calculation": str(
                values.get("tax_cents", values.get("amount_cents_exact", ""))
            ),
            "discrepancy_found": False,
            "discrepancy_amount_eur": 0,
            "discrepancy_direction": "keine",
            "relevant_rule": "§§1924,1931,1371,2303 BGB; §§10,15,16,19 ErbStG",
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
    row = await source.json("inheritance_rules", date(2026, 1, 1))
    return {"inheritance_rules": row}, {
        "year": 2026,
        "parameter_versions": [f'inheritance_rules@{row.get("valid_from")}'],
        "parameters": {
            "inheritance_rules": {k: str(v) if isinstance(v, date) else v for k, v in row.items()}
        },
    }


def summarise_extraction(extraction: dict[str, Any]) -> dict[str, Any]:
    return {
        k: v for k, v in extraction.items() if k in _ENUMS and isinstance(v, str) and v in _ENUMS[k]
    }


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Doppelte JSON-Felder.")
        result[k] = v
    return result


def cross_check_extraction(extraction: dict[str, Any], document: str) -> list[str]:
    extraction.clear()
    extraction["calculation_type"] = "statutory_shares"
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
        if facts.get("calculation_type") not in _TYPES:
            raise ValueError("Berechnung fehlt.")
        extraction.clear()
        extraction.update(facts)
        return []
    except (ValueError, TypeError, KeyError):
        return [
            (
                "Qualifizierter CITIZEN_INHERITANCE_FACTS:-Block fehlt oder ungültig; "
                "keine Modellbestätigungen übernehmen."
            )
        ]


INHERITANCE_CALCULATOR = Calculator(
    id="inheritance_checks",
    extraction_prompt=(
        "Nur einen ausdrücklichen CITIZEN_INHERITANCE_FACTS:-JSON-Block "
        "übernehmen. Keine Bestätigungen erfinden, keine Namen oder Drittdaten. "
        "Unterstützte Typen statutory_shares, compulsory_share, inheritance_tax, "
        "limitation; Jahr 2026; Beträge ganze Cent."
    ),
    explanation_prompt=(
        "Nur deterministische Ergebnisse erklären; unavailable bleibt offen. "
        "Keine eigene Rechnung, Anspruchszusage oder Steuerfestsetzung. JSON: "
        "enriched_calculations (index, commentary), overall_assessment (summary, "
        "recommended_action)."
    ),
    load_parameters=load_parameters,
    process=process_extraction,
    summarise_extraction=summarise_extraction,
    cross_check=cross_check_extraction,
    referral_hint=(
        "Offene Erb-, Pflichtteils-, Steuer- und Fristfragen qualifiziert für die"
        " eigene Angelegenheit prüfen lassen."
    ),
)
CALCULATORS = (INHERITANCE_CALCULATOR,)
