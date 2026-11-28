"""Criminal sources preserve official law identities across adapters."""

from datetime import date

import pytest
from bs4 import BeautifulSoup

from app.citations.parser import parse_citations
from app.db.models import SOURCE_TYPE_ALLOWED
from app.services import corpus
from app.services.retrieval import _STATUTE_TO_SOURCE_TYPE, _extract_norm_references

SOURCES = {
    "stgb": ("StGB", "stgb"),
    "jgg": ("JGG", "jgg"),
    "sgb14": ("SGB XIV", "sgb_14"),
    "stpo": ("StPO", "stpo"),
}


@pytest.mark.parametrize("key", SOURCES)
def test_criminal_source_identity(key):
    law, slug = SOURCES[key]
    assert key in SOURCE_TYPE_ALLOWED
    assert corpus.gii_source_slugs()[key] == slug
    assert corpus.CORPUS_SOURCE_METADATA[key]["checked_by_default"] is False
    assert parse_citations(f"§ 1 {law}")[0].source_type == key
    assert _extract_norm_references(f"§ 1 {law}") == [f"§ 1 {law}"]
    assert _STATUTE_TO_SOURCE_TYPE[law] == [key]
    soup = BeautifulSoup(
        '<div class="jnnorm"><span class="jnenbez">§ 1</span>'
        '<div class="jurAbsatz">(1) Synthetic.</div></div>',
        "html.parser",
    )
    chunk = corpus._parse_law_sections(soup, key, law, date(2026, 11, 28), f"/{slug}/")[0]
    assert chunk["hierarchy_path"] == f"{law} > § 1 > Abs. 1"
    assert corpus._infer_law_name(soup, key) == law
