"""(7.615.00, 7.616.00) A stored Kiro key and its ended listing, as the agents API's tests seed them: the key's row, the
lock naming the listing (D2b-2's ``KIRO_MODELS``) and the runtime's result for it (``KIRO_LISTING#``). The Registry's Kiro
picks (test_agents_engineering_registry_kiro.py) and the judgement seats' Kiro lines
(test_agents_engineering_judgement_fable.py) read them."""
from __future__ import annotations

from shared import agents_store as store
from shared import engineering_kiro_key as kiro_key
from shared import engineering_kiro_listing as kiro_listing
from shared.engineering_settings_rows import setting_partition

STORED_AT = '2026-12-18T04:00:00+00:00'
LISTED_AT = '2026-12-18T05:00:00+00:00'
LISTING_ID = '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'


def stored_listing(models: list[str]) -> None:
    """A key stored at ``STORED_AT`` by alice, and its listing, ended at ``LISTED_AT``, naming ``models``."""
    table = store.get_agents_table()
    table.put_item(Item={'pk': setting_partition('engineering', None), 'sk': kiro_key.KEY_SK, 'set': True, 'last4': 'abcd',
                         'stored_at': STORED_AT, 'stored_by': 'alice'})
    table.put_item(Item={'pk': setting_partition('engineering', None), 'sk': kiro_listing.MODELS_SK,
                         'listing': {'id': LISTING_ID, 'started_at': 1, 'by': 'alice', 'key_at': STORED_AT}})
    table.put_item(Item={'pk': kiro_listing.LISTING_PK, 'sk': LISTING_ID, 'models': models, 'listed_at': LISTED_AT,
                         'cli_version': '3.12.0', 'unread': ''})
