"""The feedback catalogue names the pending mark (8.00.00, G177; GET /feedback/catalogue, docs/data-catalogue.md): what
``enrichment`` means, its one value read from the code that writes it, and the re-enrich pass's change reason."""
from __future__ import annotations

from shared.enrichment_pending import ENRICHMENT_FIELD, PENDING
from shared.feedback_catalogue import catalogue
from shared.silver_provenance import REASON_ENRICHMENT_RETRY


def _field(name: str) -> dict:
    [entry] = [field for field in catalogue()['fields'] if field['name'] == name]
    return entry


def test_the_mark_is_catalogued_with_its_one_value():
    entry = _field(ENRICHMENT_FIELD)
    assert (entry['values'], entry['set_by'], entry['pii'], entry['always_present']) == (
        [PENDING], ['processor', 'reprocess'], 'none', False)
    assert 're-enrich pass' in entry['meaning']


def test_the_re_enrich_pass_s_reason_is_a_change_reason():
    assert REASON_ENRICHMENT_RETRY in _field('change_reason')['values']
