"""M2's participant-asks step (7.482.00, working; A2b of participant_asks, the Mac's 19:43 blocker families): the
deployment's asks into default's workspace form (shared/participants_asks.py, 7.454.00): each ask's partition (``META``,
its recipients) as ``WS#{d}#ASK#{id}``, the listing's ``gsi1pk`` as ``WS#{d}#ASKS``, each recipient's mirror as
``WS#{d}#PERSON#{p}`` / ``ASK#{id}``; each partition listed in ``WS#{d}#PARTICIPANTS`` first, so default's hard delete
reaches it. The tokens stay where they are (M3 stamps them in place), the send counts expire where they are.
Against moto."""
from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from shared.participants_asks import asks_of_person, get_ask, recipient_rows
from shared.participants_keys import indexed_partitions, participants_index_pk
from shared.test.migrate_scripts import (
    READY_DRY_RUN,
    copies_of,
    copy_deployment,
    migrate_copy_script,
    rows_by_key,
    run_copy_step,
)
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-pa1234'
ASK_ID = 'ask_0123456789abcdef'
PERSON_ID = 'per_0123456789abcdef'
META = {'pk': f'ASK#{ASK_ID}', 'sk': 'META', 'ask_id': ASK_ID, 'subject': 'How did it go?', 'status': 'sent',
        'created_by': 'sub-ada', 'created_by_email': 'ada@example.com', 'created_at': '2026-12-01T09:00:00+00:00',
        'counts': {'recipients': 1, 'sent': 1}, 'gsi1pk': 'ASKS', 'gsi1sk': f'2026-12-01T09:00:00+00:00#{ASK_ID}'}
RECIPIENT = {'pk': f'ASK#{ASK_ID}', 'sk': f'RCPT#{PERSON_ID}', 'person_id': PERSON_ID, 'status': 'sent',
             'response_token_hash': 'a' * 64}
MIRROR = {'pk': f'PERSON#{PERSON_ID}', 'sk': f'ASK#{ASK_ID}', 'ask_id': ASK_ID, 'added_at': '2026-12-01T09:00:00+00:00'}
#: Not this step's: the person (the participants' step), a token (moved in place by M3), the day's send count (kept).
PERSON = {'pk': f'PERSON#{PERSON_ID}', 'sk': 'META', 'person_id': PERSON_ID, 'email': 'kim@example.com'}
TOKEN = {'pk': f'TOKEN#{"a" * 64}', 'sk': 'RESPONSE', 'ask_id': ASK_ID, 'person_id': PERSON_ID}
COUNT = {'pk': 'SENDCOUNT#2026-12-01', 'sk': 'COUNT', 'count': 1}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    seeded = {'voc-participants': [META, RECIPIENT, MIRROR, PERSON, TOKEN, COUNT]}
    for found in copy_deployment(script, (), tables=seeded):
        found.participants = found.tables['voc-participants']
        yield found


def _index(deployment: Any) -> set[str]:
    scope = WorkspaceScope(deployment.ws)
    rows = deployment.participants.query(KeyConditionExpression='pk = :pk',
                                         ExpressionAttributeValues={':pk': participants_index_pk(workspace=scope)})
    return {str(row['sk']) for row in rows['Items']}


def test_the_step_is_the_familys_own_and_the_tokens_move_in_place(script):
    families = script.m1.families
    assert script.COPY_STEPS['participant-asks'] == ('voc-participants', ('participant_asks',))
    assert ('voc-participants', 'participant_asks') in families.STEPPED
    assert 'participant_tokens' in families.MOVED_IN_PLACE
    # Each of the asks' rows is placed as the design says (classified by its keys, as M1 reads a deployment), and M1
    # no longer refuses a deployment holding them as a blocker or as awaiting a step.
    for row, family, kind in ((META, 'participant_asks', families.MOVES), (MIRROR, 'participant_asks', families.MOVES),
                              (TOKEN, 'participant_tokens', families.MOVES),
                              (COUNT, 'participant_send_counts', families.TTL)):
        form = families.classify('voc-participants', row['pk'], row['sk'])
        assert (form.family, form.kind) == (family, kind), row
        assert not families.awaiting_step(form.family, form.kind, ['voc-participants'])


def test_a_dry_run_counts_the_asks_rows_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.participants)
    report = run_copy_step(script, 'participant-asks', deployment.store, HOLDER, apply=False)

    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'participant_asks': 3})
    assert rows_by_key(deployment.participants) == before


def test_the_asks_land_on_defaults_form_listed_first_and_nothing_else_is_copied(script, deployment):
    report = run_copy_step(script, 'participant-asks', deployment.store, HOLDER)
    prefix = f'WS#{deployment.ws}#'
    copies = copies_of(deployment, deployment.participants)

    assert (report['status'], report['outcome']) == ('ready', 'copied')
    asks = {key: row for key, row in copies.items() if not key[0].endswith('#PARTICIPANTS')}
    assert set(asks) == {(f'{prefix}ASK#{ASK_ID}', 'META'), (f'{prefix}ASK#{ASK_ID}', f'RCPT#{PERSON_ID}'),
                         (f'{prefix}PERSON#{PERSON_ID}', f'ASK#{ASK_ID}')}
    meta = asks[(f'{prefix}ASK#{ASK_ID}', 'META')]
    assert (meta['gsi1pk'], meta['gsi1sk'], meta['created_by_email']) == (f'{prefix}ASKS', META['gsi1sk'],
                                                                           'ada@example.com')
    # Each copied partition listed in default's index, so default's hard delete reaches it (its owner list).
    assert {f'ASK#{ASK_ID}', f'PERSON#{PERSON_ID}'} <= _index(deployment)
    scope = WorkspaceScope(deployment.ws)
    assert {partition for sk in _index(deployment) for partition in indexed_partitions({'sk': sk}, workspace=scope)} >= {
        f'{prefix}ASK#{ASK_ID}', f'{prefix}PERSON#{PERSON_ID}'}
    # The token (M3's, in place), the send count (kept) and the person (the participants' step): none copied here.
    assert not [key for key in copies if key[0].startswith((f'{prefix}TOKEN#', f'{prefix}SENDCOUNT#'))]
    assert (f'{prefix}PERSON#{PERSON_ID}', 'META') not in copies


def test_defaults_stores_read_the_copied_ask(script, deployment):
    run_copy_step(script, 'participant-asks', deployment.store, HOLDER)
    scope = WorkspaceScope(deployment.ws)

    ask = get_ask(deployment.participants, ASK_ID, workspace=scope)
    assert ask is not None
    assert ask['subject'] == 'How did it go?'
    assert [row['person_id'] for row in recipient_rows(deployment.participants, ASK_ID, workspace=scope)] == [PERSON_ID]
    assert [row['ask_id'] for row in asks_of_person(deployment.participants, PERSON_ID, workspace=scope)] == [ASK_ID]
    # The deployment's ask is left as it was (the copy reads, never moves).
    assert get_ask(deployment.participants, ASK_ID, workspace=None) is not None


def test_a_meta_naming_another_listing_refuses_the_step_named_and_writes_nothing(script):
    for found in copy_deployment(script, (), tables={'voc-participants': [{**META, 'gsi1pk': 'PEOPLE'}]}):
        participants = found.tables['voc-participants']
        dry = run_copy_step(script, 'participant-asks', found.store, HOLDER, apply=False)
        report = run_copy_step(script, 'participant-asks', found.store, HOLDER)

        for run in (dry, report):
            assert (run.get('status'), run.get('reason'), run.get('family')) == (
                'refused', script.UNKNOWN_LISTING_INDEX, 'participant_asks')
        assert copies_of(found, participants) == {}


def test_a_rerun_copies_nothing_twice(script, deployment):
    run_copy_step(script, 'participant-asks', deployment.store, HOLDER)
    before = rows_by_key(deployment.participants)
    report = run_copy_step(script, 'participant-asks', deployment.store, HOLDER)

    assert report['status'] == 'ready'
    assert rows_by_key(deployment.participants) == before


def test_a_workspaces_own_token_is_never_the_deployments(script):
    """A workspace's token (7.480.00) shares the deployment's key form, naming its workspace in ``workspace_id``: M1
    classifies it as that workspace's row (no form), so it is never counted, copied or stamped for default."""
    families = script.m1.families
    # A live M1 scan of voc-participants reads the owner attribute beside the keys (the forms' owners decide it).
    assert families.projected('voc-participants') == ('pk', 'sk', 'workspace_id')
    theirs = {**TOKEN, 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}
    assert families.classify('voc-participants', theirs['pk'], theirs['sk'], theirs) is None
    assert families.classify('voc-participants', TOKEN['pk'], TOKEN['sk'], TOKEN).family == 'participant_tokens'


def test_a_meta_naming_no_listing_refuses_the_step(script):
    """An ask's META always names its listing; one naming none would be an ask default's erasure by email never reads."""
    unlisted = {key: value for key, value in META.items() if key not in ('gsi1pk', 'gsi1sk')}
    for found in copy_deployment(script, (), tables={'voc-participants': [unlisted]}):
        report = run_copy_step(script, 'participant-asks', found.store, HOLDER)
        assert (report.get('status'), report.get('reason'), report.get('family')) == (
            'refused', script.UNKNOWN_LISTING_INDEX, 'participant_asks')
        assert copies_of(found, found.tables['voc-participants']) == {}


def test_an_ask_partition_with_no_id_refuses_the_step(script):
    """A row of ``ASK#`` with no id names no partition default's index can list (participants_index_key's refusal):
    copied, it would be one default's hard delete never finds, so the step refuses, named, nothing written."""
    for found in copy_deployment(script, (), tables={'voc-participants': [{**RECIPIENT, 'pk': 'ASK#'}]}):
        report = run_copy_step(script, 'participant-asks', found.store, HOLDER)
        assert (report.get('status'), report.get('reason'), report.get('family')) == (
            'refused', script.UNLISTED_PARTITION, 'participant_asks')
        assert copies_of(found, found.tables['voc-participants']) == {}


# ── M3's delta: an ask deleted since M2 (7.502.00) ───────────────────────────

FREEZE = 'frz-1'
#: Every copy table the delta-gone step walks but voc-aggregates (copy_deployment's own), as its own tests seed them.
WALKED = ('voc-feedback', 'voc-memory', 'voc-conversations', 'voc-watermarks', 'voc-projects', 'voc-agents',
          'voc-radar', 'voc-feature-requests')
#: A tombstone's attributes (migrate_copy.py ``gone_tombstone``): no key, no content.
TOMBSTONE_FIELDS = {'pk', 'sk', 'family', 'holder', 'release', 'at', 'reason', 'state'}


@pytest.fixture
def walked(script):
    """The asks' deployment beside every other table the delta-gone step walks (empty), its asks copied by M2."""
    seeded = {name: [] for name in WALKED}
    seeded['voc-participants'] = [META, RECIPIENT, MIRROR, PERSON, TOKEN, COUNT]
    for found in copy_deployment(script, (), tables=seeded):
        found.participants = found.tables['voc-participants']
        assert run_copy_step(script, 'participant-asks', found.store, HOLDER)['status'] == 'ready'
        yield found


def _with_the_person(script, world: Any) -> None:
    """M2's participants step too: the person's META copied into default's ``PERSON#`` partition beside the mirror."""
    assert run_copy_step(script, 'participants', world.store, HOLDER)['status'] == 'ready'
    assert (f'WS#{world.ws}#PERSON#{PERSON_ID}', 'META') in copies_of(world, world.participants)


def _delta_gone(script, store: Any) -> dict[str, Any]:
    """M3's delta-gone step (the apply) in a delta pass."""
    return script.STEP_RUNS['delta-gone'](dataclasses.replace(store, delta=FREEZE), lambda: READY_DRY_RUN, apply=True,
                                          holder=HOLDER, now=script.m1.utc_now)


def _gone_in_the_deployment(world: Any, *rows: dict[str, Any]) -> None:
    for row in rows:
        world.participants.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})


def _tombstones(world: Any) -> list[dict[str, Any]]:
    """Default's tombstones, each whole; none naming the ask or the person."""
    found = [row for (pk, sk), row in rows_by_key(world.workspaces).items()
             if pk == f'WS#{world.ws}' and str(sk).startswith('MIGRATION#tombstone#participant_asks#')]
    assert all(set(row) == TOMBSTONE_FIELDS and row['state'] == 'deleted' for row in found)
    assert ASK_ID not in str(found)
    assert PERSON_ID not in str(found)
    return found


def test_an_ask_its_sender_deleted_since_m2_goes_from_default_and_the_persons_index_row_stays(script, walked):
    """``delete_ask`` in the deployment (its META, its recipients, their mirrors): each copy goes with its tombstone,
    the ask partition's index row once nothing of it is left; the person's own copy (M2's participants step) keeps
    their partition, so its index row stays."""
    _with_the_person(script, walked)
    _gone_in_the_deployment(walked, META, RECIPIENT, MIRROR)

    report = _delta_gone(script, walked.store)

    prefix = f'WS#{walked.ws}#'
    assert (report['status'], report.get('outcome'), report.get('deleted')) == (
        'ready', 'applied', {'participant_asks': 3})
    copies = copies_of(walked, walked.participants)
    assert not [key for key in copies if key[0] == f'{prefix}ASK#{ASK_ID}' or key[1] == f'ASK#{ASK_ID}']
    assert (f'{prefix}PERSON#{PERSON_ID}', 'META') in copies
    assert f'ASK#{ASK_ID}' not in _index(walked)
    assert f'PERSON#{PERSON_ID}' in _index(walked)
    assert len(_tombstones(walked)) == 3


def test_a_persons_partition_left_with_nothing_has_its_index_row_dropped(script, walked):
    """Without the person's copy, the mirror was all of their partition in default: its index row goes too."""
    _gone_in_the_deployment(walked, META, RECIPIENT, MIRROR)

    _delta_gone(script, walked.store)

    assert {f'ASK#{ASK_ID}', f'PERSON#{PERSON_ID}'}.isdisjoint(_index(walked))


def test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed(script, walked):
    """``delete_ask`` deletes the recipients' rows and mirrors before the META: one cut short leaves the META. Those two
    copies go, each with its tombstone; the ask's META and its partition's index row stay."""
    _gone_in_the_deployment(walked, RECIPIENT, MIRROR)

    report = _delta_gone(script, walked.store)

    prefix = f'WS#{walked.ws}#'
    assert report.get('deleted') == {'participant_asks': 2}
    copies = copies_of(walked, walked.participants)
    assert (f'{prefix}ASK#{ASK_ID}', 'META') in copies
    assert (f'{prefix}ASK#{ASK_ID}', f'RCPT#{PERSON_ID}') not in copies
    assert (f'{prefix}PERSON#{PERSON_ID}', f'ASK#{ASK_ID}') not in copies
    assert f'ASK#{ASK_ID}' in _index(walked)
    assert len(_tombstones(walked)) == 2


def test_an_erasure_by_email_still_stops_m3_on_the_persons_partition(script, walked):
    """The erasure (shared/participants_erasure.py) strips each recipient row, kept, and deletes the person's whole
    partition, their META with their mirrors: the META is the ``participants`` family's, still unplaced, so M3 refuses
    by name and deletes nothing, the asks' copies kept."""
    _with_the_person(script, walked)
    walked.participants.update_item(Key={'pk': RECIPIENT['pk'], 'sk': RECIPIENT['sk']},
                                    UpdateExpression='REMOVE response_token_hash')
    _gone_in_the_deployment(walked, PERSON, MIRROR)
    before = copies_of(walked, walked.participants)

    report = _delta_gone(script, walked.store)

    assert (report['status'], report.get('reason')) == ('refused', 'delta_gone_unplaced')
    assert report['gone'] == {'participant_asks': 1, 'participants': 1}
    assert copies_of(walked, walked.participants) == before
