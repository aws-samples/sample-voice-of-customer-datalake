"""voc-retention and the voice sessions' scratch (the owner's "Fix it first", 2026-12-13; voc-lead's 09:07 (a);
jobs/retention/voice_scratch.py), on moto: an erasure's lineage passes list the scope's voice scratch, read each
session's ``evidence.json`` alone, and delete whole (every version of its evidence and transcript parts) the sessions
whose evidence cites what the scope's tombstones name; the others are left. In every walked scope: the deployment's
``scratch/voice/`` (default's before the move) on the deployment's pass, a workspace's ``ws/{ws}/scratch/voice/`` on
its own. Unreadable or malformed evidence and a place past the cap fail the job, named."""
from __future__ import annotations

import json
from typing import Any, Final
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from jobs.retention import handler, voice_scratch
from jobs.retention.test.conftest import BUCKET, erasure_job, erasure_rows, put_feedback
from jobs.retention.test.test_workspace_erasure import put_workspace_feedback
from shared import voice_sessions
from shared.retention import VOICE_SCRATCH_COUNTER
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_TWO: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
JOB_ID: Final = 'er_00000000beef'
JANE: Final = {'email': 'jane@example.com'}
#: Session ids, as shared/voice_sessions.py makes them (uuid4).
CITES_JANE, CITES_JOHN, INTERVIEW, LATER = (f'{n}f8fad5b-d9cb-469f-a165-70867728950e' for n in '0123')


def _session(aws, prefix: str, session: str, cited: list[str] | None, *, parts: int = 2) -> str:
    """One session's scratch as its start and its relay leave it: the evidence (citing ``cited``; None: a product
    interview's, which cites nothing) and ``parts`` transcript parts, each written twice (two versions). Its folder."""
    folder = f'{prefix}{session}/'
    pack: dict[str, Any] = {'version': 1, 'session_id': session, 'persona': {'name': 'Maria'}}
    if cited is not None:
        pack['evidence'] = [{'feedback_id': one, 'text': f'Review {one}, quoted.', 'source_platform': 'web'}
                            for one in cited]
    else:
        pack['kind'] = 'product_interview'
    bodies = {f'{folder}evidence.json': json.dumps(pack).encode(),
              **{f'{folder}transcript/part-{n:04d}.json': b'{"turns": [{"text": "Words."}]}' for n in range(1, parts + 1)}}
    for key, body in bodies.items():
        for _ in range(2):
            aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=body, Tagging='voc-scratch=voice')
    return folder


def _versions(aws, prefix: str) -> int:
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=prefix)
    return len(page.get('Versions', [])) + len(page.get('DeleteMarkers', []))


def _erase(aws, context) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE['email'], legal_basis='GDPR art. 17'),
                                context)


@pytest.fixture
def voice():
    with patch.object(handler, 'VOICE_SCRATCH_ERASURE', True):
        yield


@pytest.mark.usefixtures('voice')
class TestTheDeploymentsScratch:
    def test_a_session_citing_an_erased_review_goes_whole_every_version_and_the_others_stay(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        put_feedback(aws, 'f2', metadata={'email': 'john@example.com'})
        gone = _session(aws, 'scratch/voice/', CITES_JANE, ['f2', 'f1'])
        kept = [_session(aws, 'scratch/voice/', CITES_JOHN, ['f2']), _session(aws, 'scratch/voice/', INTERVIEW, None)]

        result = _erase(aws, worker_context)

        assert result['status'] == 'completed'
        assert _versions(aws, gone) == 0
        assert [_versions(aws, folder) for folder in kept] == [6, 6]
        job, audit = erasure_rows(aws, JOB_ID)
        assert (job[VOICE_SCRATCH_COUNTER], audit[VOICE_SCRATCH_COUNTER]) == (1, 1)

    def test_a_session_across_pages_is_found_and_the_listing_resumes_after_it(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        kept = _session(aws, 'scratch/voice/', CITES_JOHN, ['f2'], parts=3)
        gone = _session(aws, 'scratch/voice/', INTERVIEW.replace('2', '9', 1), ['f1'], parts=3)

        with patch.object(voice_scratch, 'PAGE_SIZE', 2):
            assert _erase(aws, worker_context)['status'] == 'completed'

        assert (_versions(aws, kept), _versions(aws, gone)) == (8, 0)



class TestWithoutTheSwitch:
    def test_no_scratch_is_listed(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        folder = _session(aws, 'scratch/voice/', CITES_JANE, ['f1'])
        assert _erase(aws, worker_context)['status'] == 'completed'
        assert _versions(aws, folder) == 6
        assert VOICE_SCRATCH_COUNTER not in erasure_rows(aws, JOB_ID)[0]


@pytest.mark.usefixtures('voice')
class TestAWorkspacesScratch:
    def test_its_own_place_is_reached_never_another_workspaces_nor_the_deployments(self, aws, worker_context):
        put_workspace_feedback(aws, WS, 'f1', metadata=JANE)
        gone = _session(aws, f'ws/{WS}/scratch/voice/', CITES_JANE, ['f1'])
        kept = [_session(aws, f'ws/{WS}/scratch/voice/', CITES_JOHN, ['f9']),
                # The same id in another workspace and in the deployment is theirs, not erased.
                _session(aws, f'ws/{WS_TWO}/scratch/voice/', CITES_JANE, ['f1']),
                _session(aws, 'scratch/voice/', CITES_JANE, ['f1'])]

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _versions(aws, gone) == 0
        assert [_versions(aws, folder) for folder in kept] == [6, 6, 6]
        assert erasure_rows(aws, JOB_ID)[0][VOICE_SCRATCH_COUNTER] == 1


@pytest.mark.usefixtures('voice')
class TestFailingClosed:
    @pytest.mark.parametrize('body', [b'not json', b'[1, 2]', b'{"evidence": {"f1": 1}}',
                                      b'{"evidence": [{"text": "no id"}]}', b'{"evidence": [{"feedback_id": ""}]}'])
    def test_evidence_that_is_not_a_pack_fails_the_job_named(self, aws, worker_context, body):
        put_feedback(aws, 'f1', metadata=JANE)
        aws['s3'].put_object(Bucket=BUCKET, Key=f'scratch/voice/{CITES_JANE}/evidence.json', Body=body)
        later = _session(aws, 'scratch/voice/', LATER, ['f1'])

        result = _erase(aws, worker_context)

        assert result['status'] == 'failed'
        assert erasure_rows(aws, JOB_ID)[0]['error'] == ('Run failed (VoiceEvidenceUnreadable): '
                                                         + voice_scratch.VoiceEvidenceUnreadable.what_to_do)
        assert _versions(aws, later) == 6   # (a rerun once it is fixed reaches it)

    def test_evidence_that_cannot_be_read_fails_the_job_named(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        _session(aws, 'scratch/voice/', CITES_JANE, ['f1'])
        real = aws['s3'].get_object

        def denied(**kwargs: Any) -> Any:
            if kwargs['Key'].startswith('scratch/voice/'):
                raise ClientError({'Error': {'Code': 'AccessDenied', 'Message': 'Access Denied'}}, 'GetObject')
            return real(**kwargs)

        with patch.object(aws['s3'], 'get_object', side_effect=denied):
            result = _erase(aws, worker_context)

        assert result['status'] == 'failed'
        assert 'VoiceEvidenceUnreadable' in erasure_rows(aws, JOB_ID)[0]['error']

    def test_a_place_past_the_cap_fails_the_job_named(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        for session in (CITES_JOHN, INTERVIEW):
            _session(aws, 'scratch/voice/', session, ['f2'])

        with patch.object(voice_scratch, 'PAGE_SIZE', 2), patch.object(voice_scratch, 'MAX_PAGES', 1):
            result = _erase(aws, worker_context)

        assert result['status'] == 'failed'
        assert erasure_rows(aws, JOB_ID)[0]['error'] == ('Run failed (VoiceScratchUnbounded): '
                                                         + voice_scratch.VoiceScratchUnbounded.what_to_do)

    def test_a_refused_delete_fails_the_job(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        _session(aws, 'scratch/voice/', CITES_JANE, ['f1'])
        with patch.object(voice_scratch, 'delete_every_version', return_value=1):
            assert _erase(aws, worker_context)['status'] == 'failed'


class TestTheParts:
    @pytest.mark.parametrize(('key', 'session'), [
        (f'scratch/voice/{CITES_JANE}/evidence.json', CITES_JANE),
        (f'scratch/voice/{CITES_JANE}/transcript/part-0001.json', None),
        ('scratch/voice/not-a-session/evidence.json', None),
        (f'scratch/voice/{CITES_JANE}/x/evidence.json', None),
        (f'scratch/document_jobs/{CITES_JANE}/evidence.json', None),
    ])
    def test_session_of(self, key, session):
        assert voice_scratch.session_of(key, 'scratch/voice/') == session

    def test_the_places(self):
        assert voice_scratch.place(None) == voice_sessions.SCRATCH_PREFIX == 'scratch/voice/'   # (LOCKSTEP)
        assert voice_scratch.place(WorkspaceScope(WS)) == f'ws/{WS}/scratch/voice/'

    def test_a_product_interview_cites_nothing(self):
        assert voice_scratch.cited_ids({'kind': 'product_interview'}) == []

    @pytest.mark.parametrize('at', [{voice_scratch.AFTER: f'ws/{WS}/scratch/voice/x'}, {voice_scratch.AFTER: 3},
                                    {voice_scratch.PAGES: -1}, {voice_scratch.PAGES: True}, {voice_scratch.PAGES: '2'}])
    def test_a_carried_cursor_of_the_wrong_shape_fails(self, at):
        with pytest.raises(ValueError, match='a carried voice scratch'):
            voice_scratch.VoiceScratch(object(), BUCKET).step({}, None, at, lambda _ids: set())
