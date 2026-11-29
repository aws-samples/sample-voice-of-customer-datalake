"""Move the retention windows to the platform's retention defaults: the 7.133.00 upgrade step (projects 3h-M0c).

docs/multi-workspace.md, "The retention windows' platform home"; CHANGELOG 7.133.00, "Upgrade notes". Before 7.133.00 a
source's window and its legal basis (``retention_days``, ``retention_legal_basis``) lived in the deployment's source
profiles, ``SETTINGS#sources`` / ``config`` in voc-aggregates. From 7.133.00 every reader takes them from one platform
row, ``PLATFORM#retention`` / ``config`` (lambda/shared/retention_defaults.py), and refuses by name while it is absent.
This step, run once 7.133.00 is live everywhere, with the operator's own credentials, in this order and never another:

1. reads the platform row; ``stripped`` already: ``already_moved`` (a dry run too), after checking that no profile
   holds a window again; malformed: ``row_malformed``;
2. reads the deployment's profiles (``profiles_corrupt`` when they cannot be read as profiles) and their windows;
3. checks that every function reading voc-aggregates (each with that table in its ``AGGREGATES_TABLE``) reports
   ``APP_VERSION`` 7.133.0 or later and its last update ``Successful`` (``code_not_live``): before that, an older
   function would be the only reader of a window and would lose it at step 6;
4. with ``--apply``, writes the platform row from those windows (``state`` ``written``), only if it is absent; a row
   already written whose windows differ from the profiles' (a save by the older code meanwhile) is written again from
   them, and the wait starts again;
5. waits the longest function timeout (15 minutes) plus the profiles' cache (5 minutes), counted from the row's
   ``written_at`` or the newest function's last update, whichever is later (``STRIP_WAIT_SECONDS``), so that no
   invocation of the older code, which reads windows from the profiles, is still running; an interrupted run resumes
   the wait where it stopped;
6. checks steps 2 and 3 again (a deploy or a changed window during the wait refuses: ``changed_during_move``, run
   again), then strips the two fields from every profile of ``SETTINGS#sources`` and marks the row ``stripped``, in
   one transaction conditioned on both rows as read.

DRY RUN BY DEFAULT: it reads and says what it would write, when it would strip, and what blocks it. Idempotent: a
second ``--apply`` resumes or answers ``already_moved``. It never writes a window of its own, never deletes a row, and
never touches a workspace's profiles (which hold no window). Exit status: 0 moved, already moved or a dry run that
could go ahead; 1 refused; 2 any AWS error (a permission, a throttle, an expired session), printed with its code.

Credentials: ``dynamodb:GetItem``, ``PutItem`` and ``UpdateItem`` on voc-aggregates (TransactWriteItems with them),
``lambda:ListFunctions`` and ``lambda:GetFunctionConfiguration`` (which also answers each function's environment
variables: the script reads only ``AGGREGATES_TABLE`` and ``APP_VERSION``), ``sts:GetCallerIdentity``, and
``cloudformation:DescribeStacks`` when the table is not named.

Usage (from voc-datalake/):
    .venv/bin/python scripts/retention/move_windows.py [--stack VocCoreStack]
    .venv/bin/python scripts/retention/move_windows.py --aggregates-table NAME --apply
"""
from __future__ import annotations

import sys
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

# This folder (the retention scripts' shared CLI, which puts lambda/ on the path) and scripts/projects (who applied).
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[2]))

import retention_common
from botocore.exceptions import BotoCoreError, ClientError
from scripts.projects.switch_projects import applied_by

from shared.avatar_failure import aws_error_code
from shared.retention_defaults import (
    RETENTION_DEFAULTS_KEY,
    STATE_STRIPPED,
    STATE_WRITTEN,
    WINDOW_FIELDS,
    read_row,
    stored_windows,
)
from shared.review_registries import release_of
from shared.source_profiles import SOURCES_KIND, SOURCES_SETTINGS_KEY, stored_profiles
from shared.workspace_config import get_config_item

#: The first release whose readers take the windows from the platform row: this release's own number (it moves with
#: the release's number when it lands; lib/utils/app-version-env.ts gives every reader of voc-aggregates its
#: APP_VERSION).
FIRST_RELEASE = (7, 133, 0)
#: The longest function timeout (15 minutes) plus the source profiles' container cache (lambda/shared/
#: source_profiles.py ``_CACHE_TTL_SECONDS``, 300 s): the wait between writing the row and stripping the profiles.
LONGEST_FUNCTION_TIMEOUT_SECONDS: Final = 15 * 60
PROFILES_CACHE_SECONDS: Final = 300
STRIP_WAIT_SECONDS: Final = LONGEST_FUNCTION_TIMEOUT_SECONDS + PROFILES_CACHE_SECONDS
#: At most this many pages of ListFunctions (50 a page): an account with more stops, refusing.
MAX_FUNCTION_PAGES = 100

PLANNED, MOVED, ALREADY_MOVED, REFUSED, ERROR = 'planned', 'moved', 'already_moved', 'refused', 'error'
ROW_MALFORMED = 'row_malformed'
PROFILES_CORRUPT = 'profiles_corrupt'
CODE_NOT_LIVE = 'code_not_live'
CHANGED = 'changed_during_move'
WINDOWS_IN_PROFILES = 'windows_in_profiles'
_AGAIN = 'then run scripts/retention/move_windows.py again'
NEXT_STEPS = {
    ROW_MALFORMED: 'the platform row PLATFORM#retention / config is there but is not a retention defaults row: look '
                   f'at it (nothing was written), fix or remove it, {_AGAIN}',
    PROFILES_CORRUPT: 'the deployment\'s source profiles (SETTINGS#sources / config) cannot be read as profiles: '
                      f'save them again in Administration with the older release, {_AGAIN}; nothing was written',
    CODE_NOT_LIVE: f'deploy 7.133.00 everywhere and wait for every update to finish, {_AGAIN}; nothing was stripped',
    CHANGED: f'a deploy or a change of the profiles happened during the move, so nothing was stripped: {_AGAIN} '
             '(it writes the row again if a window changed, and waits again)',
    WINDOWS_IN_PROFILES: 'the windows were stripped, yet a deployment profile holds a window again (a save by an '
                         'older release?): the platform row is the one that applies; compare the two, set the right '
                         'window in Administration, and save the source profiles once more to drop the copy',
}
_ERROR_NEXT = ('check the credentials and their permission on voc-aggregates, Lambda and STS (the module docstring), '
               f'{_AGAIN}: it resumes where it stopped')

#: The functions reading voc-aggregates: name, ``APP_VERSION``, ``LastUpdateStatus``, ``LastModified`` (a datetime).
Functions = Callable[[], list[dict[str, Any]]]


def _read_profiles(table: Any) -> dict[str, Any] | None:
    """The deployment's stored profiles row, read strongly consistent, or None when there is none."""
    return get_config_item(table, SOURCES_KIND, SOURCES_SETTINGS_KEY, None) or None


def profile_windows(item: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """The windows the stored profiles row ``item`` holds, by source id (a profile with no days has none); ValueError
    for a corrupt row."""
    windows = {}
    for profile in stored_profiles(item or {}):
        if profile.get('retention_days') is not None:
            windows[str(profile['id'])] = {'id': str(profile['id']),
                                           **{field: profile.get(field) for field in WINDOW_FIELDS}}
    return windows


def _holding_windows(item: Mapping[str, Any] | None) -> list[str]:
    """The ids of the stored profiles that still hold a window field with a value."""
    sources = (item or {}).get('sources')
    return [str(entry.get('id')) for entry in sources if isinstance(entry, Mapping)
            and any(entry.get(field) not in (None, '') for field in WINDOW_FIELDS)] if isinstance(sources, list) else []


def not_live(functions: list[dict[str, Any]]) -> str | None:
    """Why the release is not live everywhere (None when it is): no function reads the table, or one runs a release
    older than 7.133.0 (or names none), or its last update is not ``Successful``."""
    if not functions:
        return 'no function names this table in its AGGREGATES_TABLE (is it the right table?)'
    older = next((each for each in functions if (release_of(each.get('version')) or (0,)) < FIRST_RELEASE), None)
    if older is not None:
        return f"{older.get('name')} runs a release older than 7.133.0 (or names none)"
    pending = next((each for each in functions if each.get('status') != 'Successful'), None)
    if pending is not None:
        return f"{pending.get('name')}'s last update is not Successful (LastUpdateStatus {pending.get('status')})"
    return None


def _newest(functions: list[dict[str, Any]]) -> datetime | None:
    stamps = [each['last_modified'] for each in functions if isinstance(each.get('last_modified'), datetime)]
    return max(stamps) if stamps else None


def strip_at(row: Mapping[str, Any], functions: list[dict[str, Any]], wait_seconds: int) -> datetime:
    """When the profiles may be stripped: ``wait_seconds`` after the row's ``written_at`` or the newest function's last
    update, whichever is later."""
    written = datetime.fromisoformat(str(row['written_at']))
    newest = _newest(functions)
    return max(written, newest or written) + timedelta(seconds=wait_seconds)


def _outcome(status: str, *, reason: str | None = None, next_steps: str = '', **more: Any) -> dict[str, Any]:
    return {'status': status, 'reason': reason, 'next_steps': next_steps or NEXT_STEPS.get(reason or '', ''), **more}


def _cancelled(error: ClientError) -> bool:
    return error.response.get('Error', {}).get('Code') in ('TransactionCanceledException',
                                                            'ConditionalCheckFailedException')


def _write_row(table: Any, windows: dict[str, dict[str, Any]], now: str, who: str,
               written_at: str | None) -> dict[str, Any] | None:
    """The row from ``windows`` (state ``written``), put only if absent, or, rewriting, only while it is still the
    written row of ``written_at``: the row written, or None when another writer got there first."""
    row = {**RETENTION_DEFAULTS_KEY, 'windows': [windows[key] for key in sorted(windows)], 'state': STATE_WRITTEN,
           'written_at': now, 'written_by': who, 'updated_at': now, 'updated_by': who}
    condition = ({'ConditionExpression': '#state = :written AND written_at = :at',
                  'ExpressionAttributeNames': {'#state': 'state'},
                  'ExpressionAttributeValues': {':written': STATE_WRITTEN, ':at': written_at}}
                 if written_at is not None else {'ConditionExpression': 'attribute_not_exists(pk)'})
    try:
        table.put_item(Item=row, **condition)
    except ClientError as error:
        if _cancelled(error):
            return None
        raise
    return row


def _strip(table: Any, row: Mapping[str, Any], item: Mapping[str, Any] | None, now: str) -> bool:
    """Strip the window fields from every stored profile and mark the row ``stripped``, in one transaction conditioned
    on the row as written and the profiles row as read (its ``updated_at``, or its absence): False when either
    changed."""
    mark = {'Update': {'TableName': table.name, 'Key': dict(RETENTION_DEFAULTS_KEY),
                       'UpdateExpression': 'SET #state = :stripped, stripped_at = :now',
                       'ConditionExpression': '#state = :written AND written_at = :at',
                       'ExpressionAttributeNames': {'#state': 'state'},
                       'ExpressionAttributeValues': {':stripped': STATE_STRIPPED, ':now': now,
                                                     ':written': STATE_WRITTEN, ':at': row['written_at']}}}
    if item is None:
        profiles: dict[str, Any] = {'ConditionCheck': {'TableName': table.name, 'Key': dict(SOURCES_SETTINGS_KEY),
                                                       'ConditionExpression': 'attribute_not_exists(pk)'}}
    else:
        sources = [{key: value for key, value in entry.items() if key not in WINDOW_FIELDS}
                   if isinstance(entry, Mapping) else entry for entry in item.get('sources') or []]
        seen = ({'ConditionExpression': 'updated_at = :seen', 'ExpressionAttributeValues': {':seen': item['updated_at']}}
                if 'updated_at' in item else {'ConditionExpression': 'attribute_exists(pk) AND '
                                                                     'attribute_not_exists(updated_at)'})
        profiles = {'Put': {'TableName': table.name, 'Item': {**item, 'sources': sources}, **seen}}
    try:
        # The resource's own client: it serializes the plain values as the table's calls do.
        table.meta.client.transact_write_items(TransactItems=[mark, profiles])
    except ClientError as error:
        if _cancelled(error):
            return False
        raise
    return True


def _now_iso(clock: Callable[[], datetime]) -> str:
    return clock().astimezone(UTC).isoformat()


def _start(table: Any, functions: Functions) -> tuple[dict[str, Any] | None, dict[str, Any] | None,
                                                      dict[str, dict[str, Any]], list[dict[str, Any]],
                                                      dict[str, Any] | None]:
    """Steps 1 to 3: (the row, the profiles row, their windows, the functions, an outcome that ends the run here)."""
    row = read_row(table)
    item = _read_profiles(table)
    if row is not None:
        try:
            stored_windows(row)
            if row.get('state') == STATE_WRITTEN:
                datetime.fromisoformat(str(row['written_at']))
        except (ValueError, KeyError):
            return row, item, {}, [], _outcome(REFUSED, reason=ROW_MALFORMED)
        if row.get('state') == STATE_STRIPPED:
            holding = _holding_windows(item)
            if holding:
                return row, item, {}, [], _outcome(REFUSED, reason=WINDOWS_IN_PROFILES, sources=holding)
            return row, item, {}, [], _outcome(ALREADY_MOVED, next_steps='the windows are the platform\'s already: '
                                               'nothing was written', stripped_at=row.get('stripped_at'))
    try:
        windows = profile_windows(item)
    except ValueError:
        return row, item, {}, [], _outcome(REFUSED, reason=PROFILES_CORRUPT)
    found = functions()
    why = not_live(found)
    if why is not None:
        return row, item, windows, found, _outcome(REFUSED, reason=CODE_NOT_LIVE,
                                                   next_steps=f'{why}; {NEXT_STEPS[CODE_NOT_LIVE]}')
    return row, item, windows, found, None


def run_move(table: Any, *, apply: bool, functions: Functions, identity: Callable[[], str],
             clock: Callable[[], datetime] = lambda: datetime.now(UTC),
             sleep: Callable[[float], None] = time.sleep, wait_seconds: int = STRIP_WAIT_SECONDS) -> dict[str, Any]:
    """The step (the module docstring): its outcome, as ``summary`` prints it. ``identity`` answers the caller's ARN
    (``sts:GetCallerIdentity``); ``clock`` and ``sleep`` are the wait's."""
    try:
        row, _item, windows, found, early = _start(table, functions)
        if early is not None:
            return early
        rewrite = row is not None and stored_windows(row) != windows
        if not apply:
            planned = ('write the platform row' if row is None else
                       'write the platform row again from the profiles (their windows changed) and wait again'
                       if rewrite else 'wait, then strip the profiles')
            return _outcome(PLANNED, windows=len(windows), next_steps=f'the step would {planned}; nothing was '
                            'written: run it with --apply')
        if row is None or rewrite:
            row = _write_row(table, windows, _now_iso(clock), applied_by(identity()),
                             None if row is None else str(row['written_at']))
            if row is None:
                return _outcome(REFUSED, reason=CHANGED)
        remaining = (strip_at(row, found, wait_seconds) - clock()).total_seconds()
        if remaining > 0:
            sleep(remaining)
        _again, item, windows_now, found_now, early = _start(table, functions)
        if early is not None:
            return early
        if windows_now != stored_windows(row) or _newest(found_now) != _newest(found):
            return _outcome(REFUSED, reason=CHANGED)
        if not _strip(table, row, item, _now_iso(clock)):
            return _outcome(REFUSED, reason=CHANGED)
    except (ClientError, BotoCoreError) as error:
        return _outcome(ERROR, error_code=aws_error_code(error), next_steps=_ERROR_NEXT)
    return _outcome(MOVED, windows=len(windows), written_at=row['written_at'],
                    next_steps='the windows are the platform\'s: the profiles hold none')


#: The summary's lines after the status, each printed only when the outcome holds its field (never a basis).
_SUMMARY_LINES: tuple[tuple[str, Callable[[Any], str]], ...] = (
    ('windows', lambda count: f'{count} source windows'),
    ('sources', lambda ids: 'profiles holding a window: ' + ', '.join(str(each) for each in ids)),
    ('error_code', lambda code: f'AWS error: {code}'),
    ('next_steps', str),
)


def summary(outcome: Mapping[str, Any]) -> str:
    """What the step found and what to do next, in a few lines (never a window's basis)."""
    head = str(outcome.get('status')) + (f" ({outcome['reason']})" if outcome.get('reason') else '')
    shown = [line(outcome[field]) for field, line in _SUMMARY_LINES
             if field in outcome and (field == 'windows' or outcome[field])]
    return '\n'.join([head, *shown])


def exit_code(outcome: Mapping[str, Any]) -> int:
    """0 planned, moved or already moved; 1 refused; 2 an AWS error."""
    status = outcome.get('status')
    return 0 if status in (PLANNED, MOVED, ALREADY_MOVED) else 2 if status == ERROR else 1


def aggregates_readers(lambda_client: Any, table_name: str) -> list[dict[str, Any]]:
    """Every function whose ``AGGREGATES_TABLE`` is ``table_name``, with its ``APP_VERSION`` and last update."""
    names, marker = [], None
    for _page in range(MAX_FUNCTION_PAGES):
        response = lambda_client.list_functions(**({'Marker': marker} if marker else {}))
        names += [str(each.get('FunctionName')) for each in response.get('Functions', [])
                  if ((each.get('Environment') or {}).get('Variables') or {}).get('AGGREGATES_TABLE') == table_name]
        marker = response.get('NextMarker')
        if not marker:
            break
    else:
        raise RuntimeError('more functions than the step reads')
    found = []
    for name in names:
        config = lambda_client.get_function_configuration(FunctionName=name)
        variables = (config.get('Environment') or {}).get('Variables') or {}
        modified = config.get('LastModified')
        found.append({'name': name, 'version': variables.get('APP_VERSION'), 'status': config.get('LastUpdateStatus'),
                      'last_modified': datetime.strptime(modified, '%Y-%m-%dT%H:%M:%S.%f%z') if modified else None})
    return found


def _connect(options: Any) -> tuple[Any, Any, Any] | str:
    """``(session, table, lambda client)``, or why not (an AWS error, or a core stack that names no table)."""
    try:
        session = retention_common.resolve_tables(options)
        return session, session.resource('dynamodb').Table(options.aggregates_table), session.client('lambda')
    except (ClientError, BotoCoreError) as error:
        return f'AWS error: {aws_error_code(error)}; {_ERROR_NEXT}'
    except SystemExit as stop:
        return str(stop.code)


def main(argv: list[str] | None = None) -> int:
    """Resolve the table, run the step, print the outcome; an AWS error exits 2, named."""
    options = retention_common.table_parser('Move the retention windows to the platform row (a dry run unless '
                                            '--apply).').parse_args(argv)
    connected = _connect(options)
    if isinstance(connected, str):
        print(connected, file=sys.stderr)
        return 2
    session, table, lambda_client = connected
    try:
        outcome = run_move(table, apply=options.apply,
                           functions=lambda: aggregates_readers(lambda_client, options.aggregates_table),
                           identity=lambda: str(session.client('sts').get_caller_identity()['Arn']))
    except RuntimeError as error:
        outcome = _outcome(ERROR, error_code=type(error).__name__, next_steps=str(error))
    print(summary(outcome))
    return exit_code(outcome)


if __name__ == '__main__':
    raise SystemExit(main())
