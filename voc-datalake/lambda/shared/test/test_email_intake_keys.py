"""shared/email_intake_keys.py: the sender row's key, the erased address's form and the erasure's window."""
from __future__ import annotations

import hashlib
from datetime import date

from shared.email_intake_keys import (
    DIRECTORY_MARGIN,
    SENDER_ERASURE_DAYS,
    SENDER_TTL,
    erasure_days,
    key_hash,
    sender_address_of,
    sender_directory_key,
    sender_row_key,
    sender_tail,
)
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DIGEST = hashlib.sha256(b'a@example.com').hexdigest()[:32]


def test_the_hash_is_the_first_32_hex_characters_of_the_sha256():
    assert key_hash('a@example.com') == DIGEST


def test_the_tail_names_the_kind_the_hash_and_the_day():
    assert sender_tail('a@example.com', '2026-03-02') == f'sender#{DIGEST}#2026-03-02'


def test_the_deployments_row_is_under_the_inbox_prefix():
    assert sender_row_key('a@example.com', '2026-03-02') == {'source': f'email_intake#sender#{DIGEST}#2026-03-02'}


def test_a_workspaces_row_is_under_its_prefix():
    assert sender_row_key('a@example.com', '2026-03-02', WorkspaceScope(WS)) == {
        'source': f'WS#{WS}#email_intake#sender#{DIGEST}#2026-03-02'}


def test_a_workspaces_directory_row_lists_the_row():
    assert sender_directory_key('a@example.com', '2026-03-02', WorkspaceScope(WS)) == {
        'pk': f'WS#{WS}#WATERMARK_KEYS', 'sk': f'email_intake#sender#{DIGEST}#2026-03-02'}


def test_an_erased_address_is_trimmed_and_lower_cased():
    assert sender_address_of('  A@Example.COM ') == 'a@example.com'


def test_an_erased_address_in_angle_brackets_is_read_as_the_intake_reads_a_from_header():
    assert sender_address_of('<A@Example.com>') == 'a@example.com'


def test_an_erased_address_with_a_display_name_is_read_as_the_intake_reads_a_from_header():
    assert sender_address_of('Name <a@example.com>') == 'a@example.com'


def test_an_erased_value_of_spaces_names_no_sender():
    assert sender_address_of('   ') is None


def test_an_erased_value_naming_a_domains_shared_bucket_names_no_sender():
    """The intake's ``domain:`` bucket is everyone's at that domain (unauthenticated mail): never one person's."""
    assert sender_address_of(' Domain:Example.com ') is None


def test_an_erased_value_with_no_at_sign_names_no_sender():
    assert sender_address_of('example.com') is None


def test_the_window_is_today_and_the_five_days_before():
    assert SENDER_ERASURE_DAYS == 6
    assert erasure_days(date(2026, 3, 2)) == ['2026-03-02', '2026-03-01', '2026-02-28', '2026-02-27', '2026-02-26',
                                              '2026-02-25']


def test_the_counter_window_is_its_rows_ttl_and_the_sweep_allowance():
    from shared.email_intake_keys import TTL_SWEEP_ALLOWANCE

    assert 1 + SENDER_TTL.days + TTL_SWEEP_ALLOWANCE.days == SENDER_ERASURE_DAYS


def test_the_directory_window_adds_the_directory_rows_margin():
    from shared.email_intake_keys import DIRECTORY_ERASURE_DAYS, TTL_SWEEP_ALLOWANCE

    assert 1 + SENDER_TTL.days + DIRECTORY_MARGIN.days + TTL_SWEEP_ALLOWANCE.days == DIRECTORY_ERASURE_DAYS


def test_the_directory_window_is_today_and_the_eight_days_before():
    from shared.email_intake_keys import DIRECTORY_ERASURE_DAYS

    assert DIRECTORY_ERASURE_DAYS == 9
    assert erasure_days(date(2026, 3, 2), DIRECTORY_ERASURE_DAYS) == [
        '2026-03-02', '2026-03-01', '2026-02-28', '2026-02-27', '2026-02-26', '2026-02-25', '2026-02-24', '2026-02-23',
        '2026-02-22']
