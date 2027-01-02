"""(7.615.00, slice D2a; the models note's section 6) A role's Kiro main and backup from its card's defaults and a key's
listing: the first of the two the listing has is the main, the second the backup; neither listed, the role stays on
the native harness and both are flagged. Never a third model, whatever else the listing holds; a listing is matched
by Kiro's names exactly (unverified since the 3.10.2 listing of 12-14: a different spelling flags, never guesses)."""
from __future__ import annotations

import pytest

from engineering.kiro_models import KiroPick, pick

DEFAULTS = {'main': 'claude-opus-5.5', 'backup': 'claude-sonnet-5.5'}


@pytest.mark.parametrize(('listed', 'expected'), [
    ({'claude-opus-5.5', 'claude-sonnet-5.5', 'claude-haiku-5.5'},
     KiroPick(main='claude-opus-5.5', backup='claude-sonnet-5.5', not_listed=(), on_kiro=True)),
    ({'claude-sonnet-5.5', 'claude-haiku-5.5'},
     KiroPick(main='claude-sonnet-5.5', backup=None, not_listed=('claude-opus-5.5',), on_kiro=True)),
    ({'claude-opus-5.5'},
     KiroPick(main='claude-opus-5.5', backup=None, not_listed=('claude-sonnet-5.5',), on_kiro=True)),
    ({'claude-haiku-5.5', 'gpt-5.6-sol'},
     KiroPick(main=None, backup=None, not_listed=('claude-opus-5.5', 'claude-sonnet-5.5'), on_kiro=False)),
    (set(), KiroPick(main=None, backup=None, not_listed=('claude-opus-5.5', 'claude-sonnet-5.5'), on_kiro=False)),
    ({'Claude-Opus-5.5', 'claude-opus-5-5'},
     KiroPick(main=None, backup=None, not_listed=('claude-opus-5.5', 'claude-sonnet-5.5'), on_kiro=False)),
], ids=['both', 'main-not-listed', 'backup-not-listed', 'neither-others-listed', 'empty', 'another-spelling'])
def test_the_main_and_backup_are_the_cards_two_the_listing_has_in_order(listed: set[str], expected: KiroPick):
    assert pick(DEFAULTS, listed) == expected


def test_never_a_third_model_whatever_the_listing_holds():
    chosen = pick(DEFAULTS, {'claude-haiku-5.5', 'claude-sonnet-5.5', 'auto', 'gpt-5.6-terra'})
    assert {chosen.main, chosen.backup} - {None} <= set(DEFAULTS.values())


@pytest.mark.parametrize('defaults', [{'main': 'claude-opus-5.5'}, {'main': 'x', 'backup': 'x'}, {}],
                         ids=['no-backup', 'backup-is-main', 'none'])
def test_defaults_the_cards_cannot_hold_are_refused(defaults: dict[str, str]):
    with pytest.raises(ValueError, match='a card names its Kiro main and another backup'):
        pick(defaults, {'x'})
