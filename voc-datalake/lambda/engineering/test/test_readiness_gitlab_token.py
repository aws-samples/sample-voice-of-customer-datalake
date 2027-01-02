"""Readiness's rotation reminder for a GitLab connection's project access token (8.00.00, G256, engineering/readiness.py
``write_token``): its days left from the expiry GitLab reported at the save (stored on the row), a warning 14 days or
fewer before it, a failure once expired or when no expiry is stored; never required (Enable is not refused by it). An
expired token fails the required ``connection`` check instead (8.00.00 review: GitLab stops it, so no run reads or
writes the project)."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import date

import pytest

from engineering.readiness import REQUIRED, TOKEN_WARN_DAYS, Check, Settings, evaluate
from engineering.test.test_readiness import ROW, SETTINGS, SUBJECT, Ports

TODAY = date(2026, 11, 20)
ON_TODAY: Settings = replace(SETTINGS, today=TODAY)


def gitlab_row(expires: str | None = '2027-11-01', **change: object) -> dict[str, object]:
    return {**ROW, 'host': 'gitlab', 'repository': 'example-org/payments/refund-service', 'credential_kind': None,
            'app_id': None, 'installation_id': None, 'credential_set': True, 'token_expires_at': expires, **change}


def write_token(row: Mapping[str, object]) -> Check:
    found = evaluate(SUBJECT, Ports(rows={'shop': row}), ON_TODAY)
    return next(check for check in found.checks if check.id == 'write_token')


def test_the_warning_window_is_fourteen_days_as_the_fine_grained_tokens() -> None:
    assert TOKEN_WARN_DAYS == 14
    assert 'write_token' not in REQUIRED


@pytest.mark.parametrize(('expires', 'status', 'words'), [
    ('2027-11-01', 'pass', 'expires in 346 days (on 2027-11-01)'),
    ('2026-12-05', 'pass', 'expires in 15 days'),
    ('2026-12-04', 'warn', 'expires in 14 days (on 2026-12-04). Rotate it before then.'),
    ('2026-11-21', 'warn', 'expires in 1 day (on 2026-11-21)'),
    ('2026-11-20', 'fail', 'expired on 2026-11-20'),
    ('2026-10-01', 'fail', 'expired on 2026-10-01'),
    (None, 'fail', 'not set, or has no expiry stored'),
    ('not-a-day', 'fail', 'not set, or has no expiry stored'),
])
def test_a_gitlab_token_s_days_left_warn_at_fourteen_and_fail_once_expired(expires: str | None, status: str,
                                                                           words: str) -> None:
    check = write_token(gitlab_row(expires))
    assert (check.status, words in check.detail) == (status, True)
    assert ('new project access token' in check.fix) is (status != 'pass')
    assert check.docs.endswith('#repository-connectors')


def test_a_gitlab_connection_whose_token_is_not_set_fails_the_reminder() -> None:
    assert write_token(gitlab_row(credential_set=False)).status == 'fail'


def test_an_expiring_gitlab_token_never_blocks_enable_by_itself() -> None:
    found = evaluate(SUBJECT, Ports(rows={'shop': gitlab_row('2026-11-25')}), ON_TODAY)
    assert 'write_token' not in {check.id for check in found.failing}


@pytest.mark.parametrize('expires', ['2026-11-20', '2026-10-01'])
def test_an_expired_gitlab_token_fails_the_required_connection_check(expires: str) -> None:
    found = evaluate(SUBJECT, Ports(rows={'shop': gitlab_row(expires)}), ON_TODAY)
    (connection,) = (check for check in found.failing if check.id == 'connection')
    assert f'expired on {expires}' in connection.detail
    assert 'new project access token' in connection.fix


@pytest.mark.parametrize('expires', [None, '2026-11-21'])
def test_a_gitlab_token_with_no_expiry_stored_or_not_expired_leaves_the_connection_passing(
        expires: str | None) -> None:
    found = evaluate(SUBJECT, Ports(rows={'shop': gitlab_row(expires)}), ON_TODAY)
    assert 'connection' not in {check.id for check in found.failing}


def test_a_github_app_connection_still_needs_no_token_of_a_person_s() -> None:
    check = write_token(ROW)
    assert (check.status, check.detail.startswith('Not needed')) == ('pass', True)
