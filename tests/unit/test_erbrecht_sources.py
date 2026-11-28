"""Inheritance sources retain existing storage identities with official publisher names."""

from datetime import date

import pytest
from bs4 import BeautifulSoup

from app.citations.parser import parse_citations
from app.db.models import SOURCE_TYPE_ALLOWED
from app.services import corpus
from app.services.retrieval import _STATUTE_TO_SOURCE_TYPE, _extract_norm_references

SOURCES = {
    "bgb": ("BGB", "bgb"),
    "erbstg": ("ErbStG", "erbstg_1974"),
    "hoefev": ("HöfeO", "h_feo"),
    "famfg": ("FamFG", "famfg"),
}


@pytest.mark.parametrize("key", SOURCES)
def test_inheritance_source_identity(key):
    law, slug = SOURCES[key]
    assert key in SOURCE_TYPE_ALLOWED
    assert corpus.gii_source_slugs()[key] == slug
    assert parse_citations(f"§ 1 {law}")[0].source_type == key
    assert _extract_norm_references(f"§ 1 {law}") == [f"§ 1 {law}"]
    assert _STATUTE_TO_SOURCE_TYPE[law] == [key]
    soup = BeautifulSoup(
        '<div class="jnnorm"><span class="jnenbez">§ 1</span>'
        '<div class="jurAbsatz">(1) Synthetische Regel.</div></div>',
        "html.parser",
    )
    chunk = corpus._parse_law_sections(soup, key, law, date(2026, 11, 28), f"/{slug}/")[0]
    assert chunk["hierarchy_path"] == f"{law} > § 1 > Abs. 1"
    assert corpus._infer_law_name(soup, key) == law


@pytest.mark.parametrize("spelling", ["HöfeO", "HöfeV"])
def test_historical_retrieval_spelling_retains_existing_source_key(spelling):
    assert _STATUTE_TO_SOURCE_TYPE[spelling] == ["hoefev"]
    assert _extract_norm_references(f"§ 1 {spelling}") == [f"§ 1 {spelling}"]
