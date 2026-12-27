"""
VoC Anonymous Ballots API Lambda
Handles: /voting-sessions/* — a room scoring ONE PRIORITIZATION ROW from their
phones. A row is a project's set of documents, so the room scores a whole
proposal rather than whichever of its documents a QR happened to sit on.

WHY THIS IS ITS OWN HANDLER, AND ITS OWN API GATEWAY RESOURCE
------------------------------------------------------------
Two of the six routes below are served WITHOUT credentials, which is the whole
risk of this feature. They are therefore not carved out of the authenticated
`/projects/{proxy+}`: that proxy applies the Cognito authorizer to everything
beneath it, and a public exception inside it is the exact shape that once left
feedback-form update, delete and submission reads unauthenticated in this
repository. They are not added to the feedback-form routes either — those are
public for an embeddable CUSTOMER widget and a stack test pins exactly which
routes are anonymous.

So: one small handler, one resource tree (`/voting-sessions/*`), explicit methods
in `lib/stacks/api-stack.ts`, and an execution role with write access to ONE
table (the aggregates table). `lib/stacks/api-stack.test.ts` names the two public
routes in its allowlist, deliberately and in review.

THE SESSION IS THE CONTROL, NOT OBSCURITY
-----------------------------------------
A ballot is accepted only when ALL of these hold:

  * the session id in the URL addresses a real session record (128 bits of
    `secrets` entropy — unguessable, and the only thing the QR encodes),
  * the session is OPEN (closing it is the revocation, the same semantics the
    feedback form's `enabled` flag already has),
  * the session has not EXPIRED (a wall-clock bound, so a link that leaks after
    the meeting stops working even if nobody remembered to close it), and
  * the session is below its BALLOT CAP.

The cap is enforced by a CONDITIONAL ATOMIC INCREMENT on the session record, not
by a read-then-write check: a room full of phones submitting at once is exactly
the case a read-then-write loses, and a flood has to be refused by the database
rather than by arithmetic that raced. The read that happens first exists only to
give an honest error message ("closed" vs "full" vs "no such session"); the
condition is what actually holds the line. A CORRECTION goes through the same
condition, minus the cap it does not consume — see `_hold_open_session`.

AND THE TOKEN IS NEVER WRITTEN TO A LOG IN FULL. While the session is open the id
is a bearer credential, so a log line carrying it would turn log read access into
vote access. Every line in this module puts it through `_session_ref`.

ONE DEVICE, ONE BALLOT
----------------------
Every ballot lands on its own key, `BALLOT#{row_id}#anon:{ballot_id}`, where
`ballot_id` is minted HERE (never accepted from the caller) and handed back to the
device. Re-submitting with that id upserts the same record, so a phone correcting
its vote replaces it rather than adding one, and no cap is consumed. Stuffing
therefore means obtaining new ids, and each new id costs one slot of a cap that
defaults to a room's worth of people.

The `anon:` kind is why an anonymous ballot can never overwrite a signed-in
reviewer's: the reviewer half of a ballot sort key is namespaced by kind, and
`projects_handler` writes `user:{cognito_sub}`. `test_anon_ballot_key_lockstep.py`
pins the two spellings against each other — a drift there would corrupt or
overwrite real ballots silently.

WHAT A BALLOT IS NOT
--------------------
It is a decision record, not customer voice. Nothing here writes to the feedback
table or the processing queue: no enrichment, no sentiment, no persona, and no
appearance in any customer metric. This module has no client for either, and the
Lambda's role grants neither, so that split is enforced rather than remembered.

And no ballot carries the `ttl` attribute. The aggregates table expires anything
that does, so a ballot with one would quietly vanish out of the team's score weeks
later. The SESSION record carries it (its own state is worthless once it has
expired); the ballot never does.

WHAT SURFACES WHERE
-------------------
Nothing here reads or changes the aggregate. `_aggregate_scores` in
`projects_handler` already counts EVERY ballot row in the partition whatever its
kind, so a correctly keyed `anon:` ballot appears in the team's combined score,
`reviewer_count` and `score_spread` with no change to the read, its response shape
or the page that renders it.

IN A WORKSPACE
--------------
A room vote scores ONE board: the deployment's, or a workspace's own
(`WS#{ws}#PRIORITIZATION`, which `projects_handler` reads). Its session, the row's
pointer and every ballot are rows of that board's scope (`WS#{ws}#VOTING_SESSION`,
`WS#{ws}#VOTING_SESSION_ROW`; since 8.00.00 the ballots in the ballots' own partition,
`WS#{ws}#PRIORITIZATION_BALLOTS`, shared/prioritization_ballots.py), and its scoring setup is
that board's. The facilitator routes take their workspace where every project route
does (`shared.project_request_scope`, the deployment's until the flip), and are gated
on the row's project in that workspace. The public routes never read a header: a
session opened in a workspace leaves a routing row, `VOTE#{id}` / `META`
(`shared.workspace_routing`), written before the session and expiring with it, and
the phone's id finds the workspace only through it. A route to a workspace that is
not active answers as an unknown session.

AND A BALLOT MARKS ITS ROW, WHOEVER CAST IT
-------------------------------------------
An anonymous ballot is a ballot, so `_write_ballot` is a TRANSACTION rather than a
lone `update_item`: it writes the ballot and, on the row record, the freeze mark a
composition change asserts the absence of plus the counter a row delete fences on.
The alternative was an invariant that held for signed-in reviewers and not for a
room — a row carrying nothing but real anonymous votes staying recomposable, and a
room ballot landing during a delete being orphaned by it — which would have failed
precisely where the votes are least attributable and hardest to reconstruct.

Those two attribute names come from `shared.prioritization_keys`, the one definition
`projects_handler` reads too, because a drift between the two writers would be a freeze
that does not freeze and a fence that does not fence, and neither failure is loud.

The row record is also what makes CONTENTION ordinary here rather than exceptional:
every ballot of a session updates the same one, so a room submitting together
conflicts by design. `_write_ballot` retries such a cancellation instead of reporting
it, because by then the submission's cap slot is already spent and the page offers the
voter no way to try again.
"""
import json
import re
import secrets
import time
import unicodedata
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final

from aws_lambda_powertools.event_handler import Response, content_types
from botocore.exceptions import ClientError

from shared import deployment_freeze, project_access, project_gate, project_request_scope, usage_meter, write_audit
from shared import prioritization_axes as axes_mod
from shared.api import (
    api_handler,
    create_api_resolver,
    get_caller_subject,
    validate_int,
)
from shared.aws import cancelled_by_condition, get_dynamodb_resource
from shared.delete_audit import actor_from_event
from shared.exceptions import (
    ApiError,
    ConfigurationError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from shared.logging import logger, tracer
from shared.prioritization_ballots import ballots_moved, ballots_pk
from shared.prioritization_keys import (
    BALLOT_SK_PREFIX,
    BALLOT_TRANSACT_ROW_INDEX,
    PRIORITIZATION_PK,
    ROW_BALLOT_WRITES_FIELD,
    ROW_FROZEN_AT_FIELD,
    ROW_SK_PREFIX,
)
from shared.project_writes import is_project_tombstone
from shared.request_body import json_object_body, validated_text
from shared.row_ids import is_clampable_number, validated_row_id
from shared.scoped_keys import scoped_pk
from shared.tables import configured_table, get_aggregates_table, get_projects_table, get_workspaces_table

# The session keys, declared once for both bundles; the deployment's partition names re-exported (``as``) for the
# suites that seed the deployment's sessions by them.
from shared.voting_session_close import SESSION_SK_PREFIX as SESSION_SK_PREFIX
from shared.voting_session_close import (
    STATUS_CLOSED,
    STATUS_OPEN,
    open_row_session_key,
    session_key,
)
from shared.voting_session_close import VOTING_SESSION_PK as VOTING_SESSION_PK
from shared.warm_init import warm_at_init
from shared.workspace_routing import Unroutable, claim_vote_route, route_vote_id

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.type_defs import TransactWriteItemTypeDef

    from shared.project_request_scope import ProjectScope
    from shared.ws_repo import WorkspaceScope

_MISSING_ROW_MESSAGE = (
    'that prioritization row does not exist; reload the page and reopen the vote'
)

app = create_api_resolver()


# ============================================
# Session record
# ============================================
#
# Its own partition, beside the feedback-form configurations it is modelled on
# (pk='FEEDBACK_FORM', sk='FORM#{id}'): the partition key is 'VOTING_SESSION' and
# the sort key is 'SESSION#{session_id}'.
#
# Deliberately NOT in the 'PRIORITIZATION' partition. That partition is read whole
# on every page load and has a documented scale ceiling (ballots grow as documents
# x reviewers); session records would be read on every one of those loads for no
# reader's benefit and would count against the same page budget.

# The session id IS the unguessable token the QR encodes — 128 bits from
# `secrets`, which is what makes the URL alone insufficient to guess and the
# record itself the thing that authorizes a write. Prefixed so a value read out of
# a log or a table is recognisable, and so the format check below can refuse
# anything that is not one of ours before it reaches DynamoDB.
SESSION_ID_PREFIX = 'vs_'
SESSION_ID_BYTES = 16
_SESSION_ID_PATTERN = re.compile(rf'^{SESSION_ID_PREFIX}[0-9a-f]{{{SESSION_ID_BYTES * 2}}}\Z')


# Which session a ROW's open vote is — so a facilitator who reloads the page finds
# the vote they opened, and can close it, instead of being offered "Open a room
# vote" while the old link keeps accepting ballots.
#
# A POINTER ITEM per row, read with one `get_item`, rather than a Query over the
# session partition: this role is deliberately limited to Get/Put/Update (it is the
# one function two anonymous routes reach, and it must not be able to list the
# table), and a pointer keeps it there. Its own partition, so nothing that counts
# or walks the session partition sees it. It carries the session's `ttl`, so it
# cleans itself up with the session; a pointer naming a closed, expired or missing
# session simply reads as "no open vote".

# How long a session may accept ballots for. A prioritization meeting is an hour
# or two, so three hours is generous while still bounding a link that leaks: the
# facilitator closing the session is the intended revocation, and this is what
# happens when nobody remembers to.
DEFAULT_SESSION_MINUTES = 180
MIN_SESSION_MINUTES = 5
MAX_SESSION_MINUTES = 1440

# How many ballots one session may accept. Modest on purpose, in TENS rather than
# thousands: it bounds ballot stuffing (each new device id costs a slot) and it
# bounds growth of a single DynamoDB partition that is read whole on every page
# load. A room bigger than MAX_BALLOT_CAP opens a second session.
DEFAULT_BALLOT_CAP = 40
MIN_BALLOT_CAP = 1
MAX_BALLOT_CAP = 200


# ============================================
# Ballot record — the key shape shared with projects_handler
# ============================================
#
# The partition, ballot and row prefixes come from `shared.prioritization_keys`: the two
# handlers are separate Lambda bundles that cannot import each other, but both ship
# `lambda/shared`. The KIND namespace stays per handler ('anon' here, 'user' there) and
# `lambda/api/test/test_anon_ballot_key_lockstep.py` pins that the two never meet: a
# drifted kind could land on a signed-in reviewer's key and destroy their vote.
#
# The first half of the key is a ROW id — a prioritization row, which is one
# project's set of documents. This handler never reads a row record: it has no
# need to know what a row contains, only which one the facilitator opened the vote
# for, and a row's composition is `projects_handler`'s business. What that buys is
# that a room scores the whole proposal rather than one of its documents. The row
# record (`ROW_SK_PREFIX`) is read here for one purpose only: to check, at session
# creation, that the row the facilitator names exists (`_existing_row`). This module
# still never composes or interprets a row.
REVIEWER_KIND_ANON = 'anon'

# The two attributes a ballot stamps on its ROW (ROW_FROZEN_AT_FIELD,
# ROW_BALLOT_WRITES_FIELD, from `shared.prioritization_keys`, so both writers name the
# same ones). What stamping the wrong one would cost, and why
# `test_anon_row_mark_lockstep.py` pins how they are written:
#
# * `first_ballot_at` under another name is a FREEZE THAT DOES NOT FREEZE. The
#   recompose route asserts `attribute_not_exists(first_ballot_at)`, so a row whose
#   only ballots were cast in a room would stay recomposable — and those ballots
#   would end up describing documents the room never saw.
# * `ballot_writes` under another name is a FENCE THAT DOES NOT FENCE. The row
#   delete asserts that attribute has not moved since it listed the row's ballots,
#   so an anonymous ballot landing in that window would be orphaned by a delete
#   that committed anyway.
#
# Neither failure is loud. Both are the invariants #339 and #342 are about.
#
# `BALLOT_TRANSACT_ROW_INDEX` is where the ROW's write sits in the ballot transaction,
# and so which `CancellationReasons` entry says whether the row is what refused. The
# ballot's own half carries no condition, so a cancellation reported against index 0
# is not a fact about the row — see `_row_condition_failed`.

# How many times the ballot's transaction is attempted before its failure is
# reported, and how long the wait between attempts starts at.
#
# CONTENTION IS THE DESIGNED CASE HERE, WHICH IS WHY THIS EXISTS. Every ballot of a
# session `ADD`s to the SAME row record, so a room submitting on the facilitator's
# count of three contends on one item — and DynamoDB answers that with
# `TransactionCanceledException`/`TransactionConflict`, which botocore does NOT
# auto-retry (`botocore/data/_retry.json` lists `TransactionInProgressException` and
# `ReplicatedWriteConflictException`, not this one). So it arrives here.
#
# Without a retry the cost falls on the voter and is unrecoverable: the caller has
# ALREADY claimed a slot of the cap (`_hold_open_session(claim_slot=True)`), and the
# page renders a terminal panel on failure with no way to resubmit. So a contended
# room would burn slots on conflicts and then refuse ballots with `cap_reached` that
# it should have accepted.
#
# RETRIED RATHER THAN THE SLOT RELEASED, because releasing races every other
# claimer: two submissions each releasing a slot they are about to re-claim can let a
# third past the cap, and the cap is the one thing that bounds what a public route
# writes. A retry has no such interaction — the ballot's half is an upsert on the
# device's OWN key, so re-attempting it cannot double-count a vote.
#
# Small and few on purpose. The room is holding a phone waiting for the response, and
# a conflict clears in single-digit milliseconds; a long backoff would spend the
# request's remaining time to no better end than the retry it already has.
#
# WHAT THESE VALUES COST WHEN RAISED: the backoff is `time.sleep` inside the Lambda,
# so it is billed wall-clock on a PUBLIC, unauthenticated request a phone is
# waiting on — worst case with these values ~150ms (25-50ms after attempt 1,
# 50-100ms after attempt 2), which is deliberate and small next to the round trip a
# retry saves. Raising either constant raises HELD CONCURRENCY for exactly the
# contended case the retry exists to help: the room that conflicts is the room
# whose Lambdas are now also sleeping.
BALLOT_WRITE_ATTEMPTS = 3
BALLOT_WRITE_BACKOFF_SECONDS = 0.05

# Minted here, never accepted from a caller — see `_minted_ballot_id`.
BALLOT_ID_BYTES = 16
_BALLOT_ID_PATTERN = re.compile(rf'^[0-9a-f]{{{BALLOT_ID_BYTES * 2}}}\Z')

# Which axes a phone may score is the scoring setup of the board the session scores
# (`shared/prioritization_axes.py`), read per request; only ACTIVE axes are accepted.
MIN_AXIS_VALUE = 0
MAX_AXIS_VALUE = 5
# The body fields a submission carries beside the axes.
SUBMISSION_FIELDS = ('notes', 'display_name', 'ballot_id')

# The same bound `projects_handler` enforces on a signed-in reviewer's note, and
# for the same reason: the note is stored verbatim and read back on every page
# load, and the characters past the bound are content rather than a number that
# can be clamped, so an over-long note is REFUSED and not truncated.
MAX_BALLOT_NOTE_LEN = 2000

# A display name is untrusted, optional PII. Short, because it is a name and not a
# comment; sanitised, because it is stored verbatim; and never logged, never
# prompted with, never exported.
MAX_DISPLAY_NAME_LEN = 60

# What the ballot page shows the room so they know WHICH proposal they are
# scoring. Copied onto the session at creation rather than read live from the
# projects table: this Lambda has no access to that table by design, and the
# session is a record of what the facilitator put on screen.
#
# It names the ROW now — a project's set of documents — so the sentence the room
# reads is about the proposal it is scoring rather than about one document of it.
# Still `row_title` on the record and in the payload, because what it titles is
# what a ballot is keyed to; a field called `document_title` naming a row would
# be the wrong claim in the one place a public reader looks.
MAX_ROW_TITLE_LEN = 200

# ============================================
# Refusals a public caller has to be able to tell apart
# ============================================
#
# The ballot page cannot explain a bare status code: `fetchApi` discards a
# response body, and the page needs to say "this session is closed" rather than
# "something went wrong". So every refusal of a submission carries a stable,
# machine-readable `reason` beside the human sentence, and the page maps it to its
# own translated copy.
#
# Returned as an explicit `Response` rather than raised: the shared exception
# classes map to fixed statuses and carry no room for an extra field, and adding
# one to `shared/api.py` for a single caller would put unused surface in a module
# every handler imports.
REASON_NOT_FOUND = 'not_found'
REASON_CLOSED = 'closed'
REASON_EXPIRED = 'expired'
REASON_CAP_REACHED = 'cap_reached'
# A body this route cannot read: an axis that is not a number, a note past the
# bound, a ballot that scores nothing. PERMANENT, which is why it needs a reason
# of its own: the shared `ValidationError` handler answers 400 with a message and
# no `reason`, and the page reads only the reason — so every one of these arrived
# as `unknown` and was rendered as "try again in a moment", which is advice that
# can never work.
REASON_INVALID = 'invalid'
# The session's ROW was deleted, or its PROJECT was. PERMANENT and distinct from
# not_found ("this link is not a vote"): the link WAS a vote, about a proposal that
# no longer exists, and the room should be told that rather than to rescan.
REASON_GONE = 'gone'

_REFUSAL_STATUS = {
    REASON_NOT_FOUND: 404,
    REASON_CLOSED: 409,
    REASON_EXPIRED: 409,
    # 429 rather than 409: the session is in a perfectly good state and the
    # request is one too many, which is what "too many requests" means. It also
    # keeps "the room filled up" distinguishable from "the facilitator sat down"
    # for a page that shows different words for each.
    REASON_CAP_REACHED: 429,
    REASON_INVALID: 400,
    REASON_GONE: 410,
}

_REFUSAL_MESSAGE = {
    REASON_NOT_FOUND: 'This voting session does not exist',
    REASON_CLOSED: 'This voting session is closed',
    REASON_EXPIRED: 'This voting session has expired',
    REASON_CAP_REACHED: 'This voting session has reached its ballot limit',
    REASON_INVALID: 'This ballot could not be read',
    REASON_GONE: 'The proposal this vote was about has been deleted',
}


def _refusal(reason: str, message: str | None = None) -> Response:
    """One refusal shape for every reason a ballot is not accepted.

    `message` overrides the human sentence while leaving the machine-readable
    `reason` alone — used for a validation refusal, where the validator's own
    message names the field and the bound and is worth more to somebody holding a
    terminal than 'could not be read'. It never echoes submitted content: every
    validator in this module reports the field and the limit, never the value.
    """
    return Response(
        status_code=_REFUSAL_STATUS[reason],
        content_type=content_types.APPLICATION_JSON,
        body=json.dumps({
            'success': False,
            'reason': reason,
            'error': message or _REFUSAL_MESSAGE[reason],
        }),
    )


# ============================================
# Validation
# ============================================


def _table():
    return configured_table(get_aggregates_table(), 'Aggregates')


def _now() -> datetime:
    return datetime.now(UTC)


def _board_pk(workspace: 'WorkspaceScope | None') -> str:
    """The board a room vote scores: the deployment's ``PRIORITIZATION``, or the workspace's own copy of it
    (``WS#{ws}#PRIORITIZATION``, which projects_handler.py's board reads), where its rows are (and, until they are
    moved, the ballots written before 8.00.00: ``_ballot_pk``)."""
    return scoped_pk(workspace, PRIORITIZATION_PK)


def _ballot_pk(workspace: 'WorkspaceScope | None') -> str:
    """(8.00.00, G164) Where a room vote's ballot is written: the ballots' own partition, ``PRIORITIZATION_BALLOTS``
    (a workspace's ``WS#{ws}#PRIORITIZATION_BALLOTS``; shared/prioritization_ballots.py), never beside the rows."""
    return ballots_pk(workspace)


def _workspaces_table() -> Any:
    """voc-workspaces, read only to check that a routed vote's workspace is active (shared/workspace_routing.py), and
    written only with a room vote's audit row in the workspace's ``AUDIT#WS#{ws}`` (8.00.00)."""
    return configured_table(get_workspaces_table(), 'Workspaces')


#: A room vote's two audited routes, as declared (shared/write_audit.py ``record_scoped_write``).
OPEN_OPERATION: Final = 'POST /voting-sessions'
CLOSE_OPERATION: Final = 'POST /voting-sessions/<session_id>/close'


def _audit_table(workspace: str | None) -> Any:
    """Where a room vote's open or close is recorded (shared/write_audit.py): the workspace's audit in voc-workspaces,
    or the deployment's write audit in voc-aggregates."""
    return _table() if workspace is None else _workspaces_table()


def _record(operation: str, target: dict[str, object], workspace: 'WorkspaceScope | None') -> None:
    """The audit row of an accepted open or close (shared/write_audit.py ``record_scoped_write``): the actor's kind
    alone, the row's and project's ids, never the session id (the QR's credential) nor the facilitator's sub."""
    write_audit.record_scoped_write(operation=operation, target=target,
                                    actor=actor_from_event(app.current_event.raw_event), status=200,
                                    workspace=None if workspace is None else workspace.ws,
                                    table_of=_audit_table, kind_only=True)


# How much of a session id may be written to a log. The full id is the BEARER
# CREDENTIAL the QR carries: while the session is open, anyone who can read a log
# line containing it can cast a ballot, so log read access would become vote
# access. An operator needs to correlate the lines about one session and to see
# which document a session was opened for; neither needs the whole token.
#
# Eight hex characters is 32 bits of the id, which distinguishes a meeting's
# sessions from each other while leaving 96 bits unknown — and the record itself
# still has to be open, unexpired and under its cap before those bits are worth
# guessing.
SESSION_LOG_REF_CHARS = 8


def _session_ref(session_id: str) -> str:
    """A session id in a form that is safe to log.

    Every log line in this module goes through this, and every caller hands it a
    validated id. The truncation is the point: see `SESSION_LOG_REF_CHARS`.
    """
    return session_id[:len(SESSION_ID_PREFIX) + SESSION_LOG_REF_CHARS] + '...'


def _ballot_sk(row_id: str, ballot_id: str) -> str:
    """The ballot's sort key: kind-namespaced, so an anonymous ballot can never
    land on a signed-in reviewer's key.

    Both halves are known not to contain '#': the row id is checked on the
    way in (`validated_row_id`) and the ballot id is minted here as hex.
    That is what keeps `BALLOT#{id}#{kind}:{subject}` splittable by the read.
    """
    return f'{BALLOT_SK_PREFIX}{row_id}#{REVIEWER_KIND_ANON}:{ballot_id}'


def _minted_ballot_id() -> str:
    """A new device's ballot id.

    ALWAYS minted here, never taken from the request, even when the caller sends
    one that looks well-formed. A caller-chosen key would put the sort key's
    second half under the control of the one unauthenticated writer in this
    system, and the no-'#'/no-':' invariant the whole partition is parsed on would
    then rest on a validator instead of on construction. A device re-submits by
    sending back an id this function produced; anything else is treated as a first
    submission (see `_existing_ballot`).
    """
    return secrets.token_hex(BALLOT_ID_BYTES)


def _validated_session_id(raw: Any) -> str | None:
    """The session id from the URL, or None if it cannot be one of ours.

    Format-checked before any read, so a scan for `/voting-sessions/admin` or a
    1MB path segment costs no DynamoDB call. None (rather than a raise) because
    every caller answers the same 404 for "no such session": telling an anonymous
    caller apart "malformed" from "absent" only helps someone probing.
    """
    if not isinstance(raw, str):
        return None
    session_id = raw.strip()
    return session_id if _SESSION_ID_PATTERN.fullmatch(session_id) else None


def _existing_row(row_id: str, *, workspace: 'WorkspaceScope | None') -> dict | None:
    """Does a row record exist for this id — the check a session must pass to open.

    One `get_item`, the read this role already grants. A FAILED read raises
    rather than answering either way: "missing" refuses a facilitator standing
    in front of a room over a transient throttle, and "present" opens a window
    that collects unrepeatable votes the page will discard (#342). The same
    direction the signed-in save path fails in, for the same reason.

    ``workspace``: the board the row is on (None: the deployment's).
    """
    table = _table()  # its ConfigurationError is not this read's failure
    try:
        # Strongly consistent, because this read GATES the write that opens a
        # public window: the facilitator's flow is create-row-then-open-vote,
        # and an eventually-consistent read can miss a row created moments ago
        # — refusing a legitimate session with 404 in front of a room.
        response = table.get_item(
            Key={'pk': _board_pk(workspace), 'sk': f'{ROW_SK_PREFIX}{row_id}'},
            ConsistentRead=True,
        )
    except Exception as e:
        logger.exception(f'Failed to read a prioritization row before opening a session: {e}')
        raise ServiceError('Failed to open the voting session') from e
    item = response.get('Item')
    return item if isinstance(item, dict) else None


def _require_project_level(project_id: Any, level: str, missing_message: str, *,
                           scope: 'ProjectScope', for_cleanup: bool = False) -> None:
    """The caller's access to ``project_id`` at ``level``, or the contract's refusal.

    A caller who cannot even VIEW the project gets ``missing_message`` as a 404 —
    the same answer as for a missing row or session, so the refusal confirms the
    existence of nothing. A missing or unreadable project id means the record
    predates project scoping and has nothing to guard.

    ``scope``: the facilitator request's (shared/project_request_scope.py): the project is
    read in its workspace and gated on the caller's membership there, as every project route.
    """
    workspace = scope.workspace
    if not isinstance(project_id, str) or not project_id:
        return
    caller = project_gate.caller_from_event(app.current_event.raw_event)

    def read_meta() -> dict | None:
        projects = get_projects_table()
        if not projects:
            raise ConfigurationError('Projects table not configured')
        return project_gate.read_gate_meta(projects, project_id, workspace=workspace)

    project_gate.require_project_level(read_meta, caller, level, missing_message=missing_message,
                                       workspace=workspace, membership=scope.membership, for_cleanup=for_cleanup)


def _require_row_project_edit(row: dict, *, scope: 'ProjectScope') -> None:
    """Only someone who may EDIT the row's project may open a public vote on it.

    A session is a public write window onto a project's row, so it is gated like
    any other project write (`shared.project_access`). A caller who cannot even
    VIEW the project gets the same 404 as a missing row — no existence leak.
    Rows without a project id predate project scoping and have nothing to guard.
    """
    _require_project_level(row.get('project_id'), project_access.LEVEL_EDIT, _MISSING_ROW_MESSAGE, scope=scope)


def _session_project_id(item: dict, *, workspace: 'WorkspaceScope | None') -> str | None:
    """The project a session's row belongs to, for the facilitator routes' gate.

    Read off the SESSION first: `create_voting_session` copies the row's
    `project_id` onto the record, so the gate holds even after the row itself is
    deleted (a session is still readable and closable then, and still the
    project's business). A session written before that field existed falls back
    to the row record — one `get_item` on the table this role already reads —
    and a session naming no resolvable row has nothing to guard, the same reading
    an unscoped row gets.
    """
    project_id = item.get('project_id')
    if isinstance(project_id, str) and project_id:
        return project_id
    row_id = _session_row_id(item)
    row = _existing_row(row_id, workspace=workspace) if row_id else None
    row_project_id = row.get('project_id') if row else None
    return row_project_id if isinstance(row_project_id, str) and row_project_id else None


def _require_session_project_level(item: dict, level: str, *, scope: 'ProjectScope') -> None:
    """Gate a facilitator route on the session's project: VIEW to read status, EDIT to close.

    A session id is 128 bits of entropy, but it is also printed on a screen in
    front of a room, so it is not a secret from anybody who was in the meeting.
    Without this, any signed-in user who saw the QR could read the session's
    ballot count or close the vote; with it, the facilitator routes follow the
    row's project exactly as opening the session does. A caller without view
    gets the same 404 as a missing session.
    """
    # Both callers (a vote's status read and its close) are the delete's clean-up: an admin keeps the pass (7.198.00).
    _require_project_level(_session_project_id(item, workspace=scope.workspace), level, 'Voting session not found',
                           scope=scope, for_cleanup=True)


def _project_gone(project_id: Any, *, workspace: 'WorkspaceScope | None') -> bool:
    """Whether the project a session belongs to was deleted (META gone or tombstoned).

    A missing project id is a session or row from before project scoping: nothing to
    check. A failed read raises (500) rather than answering either way. The project is
    read in ``workspace`` (`project_gate.read_gate_meta`), the board the session scores.
    """
    if not isinstance(project_id, str) or not project_id:
        return False
    projects = get_projects_table()
    if not projects:
        raise ConfigurationError('Projects table not configured')
    meta = project_gate.read_gate_meta(projects, project_id, workspace=workspace)
    return meta is None or is_project_tombstone(meta)


def _status_row_gone(item: dict, workspace: 'WorkspaceScope | None') -> bool:
    """Whether the facilitator status read's session lost its ROW.

    Only the row: the project gate before it already refuses a non-admin a deleted
    project (a tombstone is a 404 there), and a project delete closes the project's
    sessions (`shared.voting_session_close`), so an admin reading one sees it closed.
    """
    row_id = _session_row_id(item)
    return bool(row_id) and _existing_row(row_id, workspace=workspace) is None


def _session_target_gone(item: dict, workspace: 'WorkspaceScope | None') -> bool:
    """Whether the row a session scores, or that row's project, has been deleted.

    Asked on the routes that would otherwise present the session as a live vote,
    because deleting a row or a project closes its session only best-effort
    (`shared.voting_session_close`) — this read is the guarantee. A session naming no
    row (one from the deployment before rows) is not "gone": `_session_state` already
    reads it as closed. `submit_ballot` asks it before refusing a closed or expired
    session (gone wins, as here); for an open one it asks only `_project_gone`, because
    its ballot write already asserts the row exists (`_RowIsGone`).
    """
    row_id = _session_row_id(item)
    if not row_id:
        return False
    row = _existing_row(row_id, workspace=workspace)
    if row is None:
        return True
    return _project_gone(item.get('project_id') or row.get('project_id'), workspace=workspace)


def _sanitized_text(raw: Any, max_length: int) -> str:
    """Free text reduced to something safe to store and to show a room.

    Control characters go rather than being escaped — a name or a title has no use
    for them, and they are what turns stored text into a forged extra line in a log
    or a terminal. The two Unicode categories are treated DIFFERENTLY, on purpose:

    * 'Cc' (C0/C1 controls, which includes newline and tab) becomes a SPACE. Simply
      deleting it would join what the submitter separated, so `'Sam\\nADMIN'` would
      read back as the single name `'SamADMIN'` — a worse outcome than the newline,
      because it fabricates a plausible name nobody typed.
    * 'Cf' (format characters: the bidi overrides and zero-width joiners) is
      DELETED, because it separates nothing. Those are what make one displayed name
      impersonate another, and turning each into a space would instead put a gap
      inside a legitimate name that needs one to render.

    Whitespace is then collapsed, so 60 spaces is not a name, and the result is
    truncated: a display name is a courtesy rather than content, so unlike a note
    there is nothing lost worth refusing the whole ballot over.
    """
    if not isinstance(raw, str):
        return ''
    cleaned = []
    for ch in raw:
        category = unicodedata.category(ch)
        if category == 'Cc':
            cleaned.append(' ')
        elif category != 'Cf':
            cleaned.append(ch)
    return ' '.join(''.join(cleaned).split())[:max_length]


def _validated_note(raw: Any) -> str | None:
    """The optional note beside the sliders, or None when there is none.

    REFUSED rather than truncated past the bound, matching the signed-in save
    path: the tail of a justification is content, and a note runs long exactly
    when it is doing the most work. The bound is pinned against that path by
    `test_anon_ballot_key_lockstep.py`, so the two cannot drift.
    """
    return validated_text(raw, 'notes', MAX_BALLOT_NOTE_LEN) or None


def _validated_axes(body: dict, axes: Iterable[dict] = axes_mod.DEFAULT_AXES) -> dict[str, int]:
    """The ACTIVE axes of the scoring setup this ballot scored, clamped into range.

    An archived metric, or an id-shaped key that is no metric, carrying a value is
    refused: the room's page was loaded before an admin changed the setup.

    At least one is REQUIRED, which is stricter than the signed-in PATCH — and
    deliberately so. That route is a patch of a durable ballot a reviewer may
    return to, so "notes only" is a legal save. This one mints a NEW record and
    consumes a slot of the session's cap, and a ballot expressing no score is not
    a vote: it would be one fewer phone in the room able to submit, in exchange
    for a row the aggregate correctly ignores.

    An axis of the wrong type is refused rather than coerced, because
    `validate_int`'s fallback would store an INVENTED 0 that the aggregate cannot
    tell from a deliberate lowest score.
    """
    if axes_mod.refused_ballot_keys(body, axes, SUBMISSION_FIELDS):
        raise ValidationError(
            'this ballot names a metric that is archived or does not exist; reload the page'
        )
    active_ids = axes_mod.active_axis_ids(axes)
    scored: dict[str, int] = {}
    for axis in active_ids:
        value = body.get(axis)
        if value is None:
            continue
        if not is_clampable_number(value):
            raise ValidationError(
                f'{axis} must be a number between {MIN_AXIS_VALUE} and {MAX_AXIS_VALUE}'
            )
        scored[axis] = validate_int(
            value,
            default=MIN_AXIS_VALUE,
            min_val=MIN_AXIS_VALUE,
            max_val=MAX_AXIS_VALUE,
        )
    if not scored:
        raise ValidationError(
            'a ballot must score at least one of: ' + ', '.join(active_ids)
        )
    return scored


# ============================================
# Session state
# ============================================


def _session_row_id(item: dict) -> str:
    """The row a session's ballots are keyed to, or '' if the record cannot name one.

    '' for a session written by the deployment BEFORE this one, which recorded a
    `document_id` and no `row_id`. Such a session is not adopted onto the document
    it names: the document id is not a row id, so every ballot would land on
    `BALLOT#{document_id}#anon:...`, a key the page resolves to no row and drops on
    read — the room votes, each phone says "thanks", and the team's score does not
    move. That silent loss is the exact failure the sort-key lockstep test exists to
    prevent, so it is not worth buying deploy continuity with.

    Instead the caller treats '' as CLOSED (see `_session_state`), which is a state
    the ballot page already has words for and the facilitator already has a button
    for: re-open, put the new QR on screen, and the room's ballots land on the row.
    """
    row_id = item.get('row_id')
    return row_id if isinstance(row_id, str) and row_id and '#' not in row_id else ''


def _session_row_title(item: dict) -> str:
    """What to call the thing being scored, tolerating a pre-row session record.

    Falls back to the legacy `document_title` purely so the facilitator's own status
    view names the session it is telling them is closed. Titling is presentation and
    a stale title misleads nobody; keying is not, which is why `_session_row_id`
    refuses the matching fallback.
    """
    for key in ('row_title', 'document_title'):
        value = item.get(key)
        if isinstance(value, str) and value:
            return value
    return ''


def _session_state(item: dict, now: datetime) -> str:
    """`STATUS_OPEN`, `STATUS_CLOSED`, or the expired reason.

    Expiry is decided by comparing the stored deadline, NOT by the record's
    absence: DynamoDB's TTL deletes an expired item within about 48 hours, so for
    up to two days after a meeting the record is still there and still says
    'open'. Reading the deadline is what makes the wall-clock bound real; the
    `ttl` attribute is only how the row eventually cleans itself up.

    A record that names no usable ROW reads as CLOSED, and that is what carries this
    change across its own deploy. A session opened by the previous deployment holds a
    `document_id` and no `row_id`; answering `open: true` for it would give a room a
    green ballot page whose every submission is then refused by `submit_ballot`, or —
    had the id been adopted — recorded on a key no aggregate reads. Closed is the one
    answer that is both true of what can be done with the session and already
    expressible on the pages: the room reads "this voting session is closed" and the
    facilitator re-opens, which composes a session on the row.
    """
    if item.get('status') != STATUS_OPEN or not _session_row_id(item):
        return REASON_CLOSED
    # A session with no readable deadline is treated as expired, i.e. fails
    # CLOSED. A missing bound on the one unauthenticated write path is not
    # something to interpret generously.
    expires_at = item.get('ttl')
    if not isinstance(expires_at, (int, float, Decimal, str)):
        return REASON_EXPIRED
    try:
        deadline = float(expires_at)
    except ValueError:
        return REASON_EXPIRED
    return STATUS_OPEN if deadline > now.timestamp() else REASON_EXPIRED


def _load_session(session_id: str, workspace: 'WorkspaceScope | None') -> dict | None:
    try:
        response = _table().get_item(Key=session_key(session_id, workspace=workspace))
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to read voting session {_session_ref(session_id)}: {e}')
        raise ServiceError('Failed to read the voting session') from e
    item = response.get('Item')
    return item if isinstance(item, dict) else None


def _session_payload(item: dict, now: datetime) -> dict:
    """The facilitator's view of a session.

    `created_by` is deliberately absent: it identifies a person, the facilitator
    reading this is the only one who can reach the route, and a field nobody
    renders is a field that ends up in a log or an export.
    """
    return {
        'session_id': item.get('session_id', ''),
        'row_id': _session_row_id(item),
        'row_title': _session_row_title(item),
        'status': item.get('status', STATUS_CLOSED),
        'state': _session_state(item, now),
        'ballot_cap': int(item.get('ballot_cap', 0)),
        'ballot_count': int(item.get('ballot_count', 0)),
        'created_at': item.get('created_at', ''),
        'expires_at': item.get('expires_at', ''),
        'closed_at': item.get('closed_at', ''),
    }


def _open_session_for_row(row_id: str, now: datetime, workspace: 'WorkspaceScope | None') -> dict | None:
    """The row's session that still ACCEPTS BALLOTS, or None.

    Follows the row's pointer and then reads the session itself, because the session
    record is the only authority on whether it is open: a pointer outlives a close
    (closing writes nothing here) and may name a session whose record is gone.
    Checking `row_id` again guards against a pointer that names another row's
    session, which no write produces but which would show one row another's QR.
    """
    try:
        response = _table().get_item(Key=open_row_session_key(row_id, workspace=workspace), ConsistentRead=True)
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to read the open voting session of row {row_id}: {e}')
        raise ServiceError('Failed to read the voting session') from e
    pointer = response.get('Item')
    session_id = _validated_session_id(pointer.get('session_id')) if isinstance(pointer, dict) else None
    session = _load_session(session_id, workspace) if session_id else None
    if not session or _session_row_id(session) != row_id:
        return None
    return session if _session_state(session, now) == STATUS_OPEN else None


def _point_row_at_session(row_id: str, session_id: str, expires: datetime, now: datetime,
                          workspace: 'WorkspaceScope | None') -> None:
    """Record ``session_id`` as the row's open vote.

    Written BEFORE the session itself, so a failure between the two leaves a pointer
    to nothing (which reads as "no open vote") rather than an open public vote that
    no page can find and therefore nobody can close from the UI.
    """
    _table().put_item(Item={
        **open_row_session_key(row_id, workspace=workspace),
        'session_id': session_id,
        'updated_at': now.isoformat(),
        # The session's own deadline: the pointer is worthless once it has passed.
        'ttl': int(expires.timestamp()),
    })


# ============================================
# Facilitator routes (Cognito-authenticated)
# ============================================


def _facilitator_scope() -> 'ProjectScope':
    """Where a facilitator route acts: the projects API's seam (shared/project_request_scope.py), so a room vote
    follows its board. The deployment's until the flip (3h-S12), whatever the header says; then a request naming a
    workspace acts on that workspace's sessions and board, gated on the caller's membership there (a non-member gets
    the one 404, before any read here). A write resolves the membership from the table, never the warm cache."""
    event = app.current_event
    return project_request_scope.project_scope(event.raw_event, fresh=event.http_method.upper() != 'GET')


@app.post('/voting-sessions')
@tracer.capture_method
def create_voting_session():
    """Open a voting session for ONE PRIORITIZATION ROW.

    Authenticated: a session is a thing that authorizes anonymous writes, so only
    a signed-in facilitator may create one, and the creator is recorded.

    ONE ROW, which is one project's set of documents — so a room scanning this QR
    scores a whole proposal, not whichever of its documents the QR sat on. That was
    the known limitation this module's docstring used to name as a separate change;
    it is this one, and what changed is a single slot in the key.

    The row is named, not composed, here: this Lambda has no access to the projects
    table by design and never interprets a row record. It does now check that one
    EXISTS (`_existing_row`, #342): a session is a public write window onto that row,
    and one opened for a row nothing describes collects a room's ballots that the
    page then discards — votes that cannot be recast. `row_title` is still copied
    onto the session so the public page can say what is being scored without
    reading anything.
    """
    scope = _facilitator_scope()
    workspace = scope.workspace
    body = json_object_body(app)
    row_id = validated_row_id(body.get('row_id'))
    row = _existing_row(row_id, workspace=workspace)
    if row is None:
        # 404 about the world, not 400 about the request: the id is well-formed
        # and the page sent one it was shown — a row created moments ago in
        # another tab, or a stale tab after this deployment re-keyed rows. The
        # id is not echoed (unbounded caller input, the module's standing rule).
        raise NotFoundError(_MISSING_ROW_MESSAGE)
    _require_row_project_edit(row, scope=scope)
    now = _now()
    existing = _open_session_for_row(row_id, now, workspace)
    if existing is not None:
        # ONE OPEN VOTE PER ROW. A second tab, a second facilitator or a double
        # click gets the vote already running rather than a second live public link
        # that only the first one's pointer could find again.
        logger.info(f'Row {row_id} already has an open voting session; returning it')
        return {'success': True, 'session': _session_payload(existing, now), 'existing': True}
    row_title = _sanitized_text(body.get('row_title'), MAX_ROW_TITLE_LEN)
    ballot_cap = validate_int(
        body.get('ballot_cap'),
        default=DEFAULT_BALLOT_CAP,
        min_val=MIN_BALLOT_CAP,
        max_val=MAX_BALLOT_CAP,
    )
    minutes = validate_int(
        body.get('expires_in_minutes'),
        default=DEFAULT_SESSION_MINUTES,
        min_val=MIN_SESSION_MINUTES,
        max_val=MAX_SESSION_MINUTES,
    )

    # Fails CLOSED (403) when the caller has no readable subject: a session whose
    # creator is a placeholder records nobody as having opened a public write
    # window.
    creator = get_caller_subject(app.current_event.raw_event)

    expires = now + timedelta(minutes=minutes)
    session_id = SESSION_ID_PREFIX + secrets.token_hex(SESSION_ID_BYTES)
    item = {
        **session_key(session_id, workspace=workspace),
        'session_id': session_id,
        'row_id': row_id,
        'row_title': row_title,
        'status': STATUS_OPEN,
        'ballot_cap': ballot_cap,
        'ballot_count': 0,
        'created_by': creator,
        'created_at': now.isoformat(),
        'updated_at': now.isoformat(),
        'expires_at': expires.isoformat(),
        # The aggregates table expires anything carrying this attribute. A session
        # is worthless once expired, so it cleans itself up. A BALLOT never
        # carries it — see the module docstring.
        'ttl': int(expires.timestamp()),
    }
    row_project_id = row.get('project_id')
    if isinstance(row_project_id, str) and row_project_id:
        # Copied off the ROW so the facilitator routes can gate on the project
        # without re-reading the row, and still after the row is deleted. Absent
        # for a row that predates project scoping — `_session_project_id` then
        # has nothing to guard, exactly as `_require_row_project_edit` had nothing.
        item['project_id'] = row_project_id

    try:
        if workspace is not None:
            # The route first: the public routes find a workspace's session only through it, so a failure after it
            # leaves a route to no session (the one `not_found`), never a session no phone can reach. It expires with
            # the session.
            claim_vote_route(_table(), session_id, workspace, now.isoformat(), int(expires.timestamp()))
        _point_row_at_session(row_id, session_id, expires, now, workspace)
        _table().put_item(Item=item)
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to open voting session for {row_id}: {e}')
        raise ServiceError('Failed to open the voting session') from e

    # TRUNCATED, because the session id is the credential the QR carries and this
    # line would otherwise hand a vote to anyone who can read a log. What an
    # operator actually needs is which row a session was opened against and
    # enough of the id to follow that session's other lines, which
    # `_session_ref` leaves intact. The creator's subject is not logged at all —
    # it identifies a person.
    logger.info(f'Opened voting session {_session_ref(session_id)} for row {row_id}')
    _record(OPEN_OPERATION, {'row_id': row_id, 'project_id': item.get('project_id')}, workspace)
    return {'success': True, 'session': _session_payload(item, now)}


@app.get('/voting-sessions')
@tracer.capture_method
def find_open_voting_session():
    """The open vote of ONE ROW, so a reloaded page can show its link and close it.

    `?row_id=` names the row. Gated like the status read (`GET /voting-sessions/{id}`):
    VIEW on the row's project, and a caller without it gets the same 404 a missing
    row gets, so the answer confirms nothing about a project they cannot see.
    Answers `session: null` when the row has no vote accepting ballots — a closed or
    expired vote is not "the row's open vote", and showing it would offer a Close
    button for something already shut.
    """
    scope = _facilitator_scope()
    params = app.current_event.query_string_parameters or {}
    row_id = validated_row_id(params.get('row_id'))
    row = _existing_row(row_id, workspace=scope.workspace)
    if row is None:
        raise NotFoundError(_MISSING_ROW_MESSAGE)
    _require_project_level(row.get('project_id'), project_access.LEVEL_VIEW, _MISSING_ROW_MESSAGE, scope=scope)
    now = _now()
    session = _open_session_for_row(row_id, now, scope.workspace)
    return {'success': True, 'session': _session_payload(session, now) if session else None}


def _gated_session(session_id: str, level: str, scope: 'ProjectScope') -> tuple[str, dict]:
    """The validated id and the record of a facilitator route's session, in the request's scope, gated on its
    project at ``level``: a malformed id, a session that is not this scope's and a caller without view all get the
    same 404."""
    validated = _validated_session_id(session_id)
    if not validated:
        raise NotFoundError('Voting session not found')
    item = _load_session(validated, scope.workspace)
    if not item:
        raise NotFoundError('Voting session not found')
    _require_session_project_level(item, level, scope=scope)
    return validated, item


@app.get('/voting-sessions/<session_id>')
@tracer.capture_method
def get_voting_session(session_id: str):
    """The facilitator's status view: is it open, and how many ballots are in."""
    scope = _facilitator_scope()
    _validated, item = _gated_session(session_id, project_access.LEVEL_VIEW, scope)
    if _status_row_gone(item, scope.workspace):
        # Its row or project was deleted: there is no vote here to watch any more.
        raise NotFoundError('Voting session not found')
    return {'success': True, 'session': _session_payload(item, _now())}


@app.post('/voting-sessions/<session_id>/close')
@tracer.capture_method
def close_voting_session(session_id: str):
    """Close the session. THIS IS THE REVOCATION.

    Idempotent, and deliberately so: "make sure nobody can vote any more" is the
    thing a facilitator does under time pressure, in front of a room, possibly
    twice. A second close answering 404 or 409 would read as "it is still open".

    Conditional on the record EXISTING rather than on its state, because
    `update_item` is an upsert: without that, closing a session id that never
    existed would create a bare `{pk, sk, status: closed}` stub.

    Gated on EDIT of the session's project, so closing follows the same policy as
    opening: the read that precedes the write exists for the gate, and the
    condition on the write keeps the 404 honest if the record vanishes between
    the two.
    """
    scope = _facilitator_scope()
    validated, _item = _gated_session(session_id, project_access.LEVEL_EDIT, scope)
    now = _now()
    try:
        response = _table().update_item(
            Key=session_key(validated, workspace=scope.workspace),
            UpdateExpression='SET #status = :closed, closed_at = :now, updated_at = :now',
            ConditionExpression='attribute_exists(sk)',
            ExpressionAttributeNames={'#status': 'status'},
            ExpressionAttributeValues={':closed': STATUS_CLOSED, ':now': now.isoformat()},
            ReturnValues='ALL_NEW',
        )
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') == 'ConditionalCheckFailedException':
            raise NotFoundError('Voting session not found') from e
        logger.exception(f'Failed to close voting session {_session_ref(validated)}: {e}')
        raise ServiceError('Failed to close the voting session') from e
    except Exception as e:
        logger.exception(f'Failed to close voting session {_session_ref(validated)}: {e}')
        raise ServiceError('Failed to close the voting session') from e

    logger.info(f'Closed voting session {_session_ref(validated)}')
    closed = response.get('Attributes', {})
    _record(CLOSE_OPERATION, {'row_id': closed.get('row_id'), 'project_id': closed.get('project_id')}, scope.workspace)
    return {'success': True, 'session': _session_payload(closed, now)}


# ============================================
# Public routes — the room's phones
# ============================================


def _routed_workspace(session_id: str) -> 'tuple[bool, WorkspaceScope | None]':
    """Which board a public request's session is on, from the server's own record only: ``(True, None)`` for the
    deployment's (no routing row), ``(True, scope)`` for an active workspace's (its ``VOTE#{id}`` row,
    shared/workspace_routing.py ``route_vote_id``), ``(False, None)`` when the row routes nowhere (a workspace deleted
    or being deleted), which the routes answer as an unknown session. A header naming a workspace is never read here:
    a phone in the room is nobody's member. After the move (shared/deployment_freeze.py ``deployment_moved``) a
    session with no routing row is the deployment's, whose board moved into default: it answers as unknown too, so
    nothing is written to the old keys (a room vote lives at most a day, its ttl). A mark that cannot be read is not
    logged or counted here (``deployment_moved`` without a reason: the session reads as the deployment's): the
    ballot's own check (``refuse_row_routed``) reads it again, refuses with the 503 and logs and counts it once, as a
    write; the config's read writes nothing."""
    try:
        routed = route_vote_id(_table(), session_id, _workspaces_table)
    except Unroutable:
        return False, None
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to read the route of voting session {_session_ref(session_id)}: {e}')
        raise ServiceError('Failed to read the voting session') from e
    if routed is None and deployment_freeze.deployment_moved():
        return False, None
    # From here on the request's lines and calls are its board's workspace's, or the deployment's (TENETS.md D8).
    usage_meter.attribute(None if routed is None else routed.ws)
    return True, routed.scope if routed is not None else None


def _public_session(session_id: str | None) -> 'tuple[dict | None, WorkspaceScope | None]':
    """A public request's session record and the board it scores; ``(None, None)`` for a malformed id (no read at
    all), an unknown session, or one whose route leads nowhere."""
    if not session_id:
        return None, None
    routable, workspace = _routed_workspace(session_id)
    if not routable:
        return None, None
    return _load_session(session_id, workspace), workspace


@app.get('/voting-sessions/<session_id>/config')
@tracer.capture_method
def get_ballot_config(session_id: str):
    """What the ballot page needs before it can show a form. PUBLIC.

    A narrow projection, written as its own dictionary rather than as
    `_session_payload` minus some keys — the same reasoning
    `item_to_widget_config` records in the feedback-form handler. This route is
    reachable by anyone holding the link, so every field here is one somebody
    chose to publish, and adding a field to the facilitator's view must not leak
    it. Notably absent: the creator, the ballot count and the cap. How full the
    room is tells a stranger how many people are in it and helps nobody fill in a
    form.

    A closed, expired or unknown session answers `open: false` with a reason
    rather than an error, because the page's job in that state is to say so in
    words. A room pointing phones at a dead QR otherwise gets a blank screen.
    """
    item, workspace = _public_session(_validated_session_id(session_id))
    if not item:
        return {
            'success': True,
            'session': {'open': False, 'reason': REASON_NOT_FOUND, 'row_title': '', 'axes': []},
        }
    if _session_target_gone(item, workspace):
        # Refused rather than described: its row title is about a deleted proposal
        # and is not this public route's to keep publishing.
        return _refusal(REASON_GONE)
    state = _session_state(item, _now())
    is_open = state == STATUS_OPEN
    return {
        'success': True,
        'session': {
            'open': is_open,
            'reason': None if is_open else state,
            # Names the ROW — a project's set of documents — so the sentence a
            # phone reads is about the proposal it is scoring. Copied off the
            # session, which is what the facilitator put on screen.
            'row_title': _session_row_title(item),
            # What the phone scores: the ACTIVE metrics of the workspace's setup,
            # names and scale ends only — weights are the team's business, not a
            # stranger's. Read only for an open room; a closed one shows no form.
            'axes': axes_mod.public_axes(_scoring_axes(workspace)) if is_open else [],
        },
    }


def _scoring_axes(workspace: 'WorkspaceScope | None') -> list[dict]:
    """The scoring setup of the board the session scores (one keyed read; ``workspace`` None: the deployment's). A
    failed read is a 500: a ballot checked against a guessed setup could store an archived metric."""
    try:
        return axes_mod.read_config(_table(), workspace=workspace)['axes']
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to read the prioritization scoring setup: {e}')
        raise ServiceError('Failed to read the scoring setup') from e


def _existing_ballot(row_id: str, session_id: str, raw_ballot_id: Any,
                     workspace: 'WorkspaceScope | None') -> str | None:
    """The ballot id this device already has ON THIS SESSION, or None.

    Two checks, and both matter:

    * FORMAT, before any read: the id goes into a sort key, and an unvalidated one
      is the single place a public caller could otherwise influence that key.
    * THE SESSION IT WAS CAST IN: a ballot id from another session must not act as
      a free pass here. Without this, one id obtained legitimately anywhere could
      correct — that is, overwrite — a ballot on any row, without ever
      consuming a cap slot.

    Anything that fails either check is not an error: it is simply not a
    correction, so the submission proceeds as a first ballot, mints a fresh id and
    pays for a slot.
    """
    if not isinstance(raw_ballot_id, str) or not _BALLOT_ID_PATTERN.match(raw_ballot_id.strip()):
        return None
    ballot_id = raw_ballot_id.strip()
    try:
        item = _stored_ballot(row_id, ballot_id, workspace)
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to read an anonymous ballot for session {_session_ref(session_id)}: {e}')
        raise ServiceError('Failed to record the ballot') from e
    if not isinstance(item, dict) or item.get('voting_session') != session_id:
        return None
    return ballot_id


def _stored_ballot(row_id: str, ballot_id: str, workspace: 'WorkspaceScope | None') -> dict | None:
    """The ballot as the board reads it (8.00.00, G164): its copy in the ballots' own partition, over the one written
    before 8.00.00 in the board's partition while the scope's move is not done (shared/prioritization_ballots.py
    ``merged_ballot``). A copy in the ballots' partition decides alone: every room write sets ``voting_session``, the
    one field asked, so it is the merged ballot's."""
    table = _table()
    sk = _ballot_sk(row_id, ballot_id)
    new = table.get_item(Key={'pk': _ballot_pk(workspace), 'sk': sk}).get('Item')
    if isinstance(new, dict):
        return new
    if ballots_moved(table, workspace):
        return None
    old = table.get_item(Key={'pk': _board_pk(workspace), 'sk': sk}).get('Item')
    return old if isinstance(old, dict) else None


def _hold_open_session(session_id: str, now: datetime, *, claim_slot: bool,
                       workspace: 'WorkspaceScope | None') -> bool:
    """Assert at WRITE TIME that the session still accepts this ballot, in one
    conditional write. False when it refuses.

    Everything the read before it checked is checked again HERE, because only this
    is race-proof: a room submitting at once means many invocations reading the
    same record and then writing, which is exactly the interleaving a
    read-then-write check loses. The read only supplied the wording of the refusal.

    Three conjuncts always hold:

    * `attribute_exists(sk)` — `update_item` is an upsert, so without this a
      submission against a deleted or invented session id would CREATE a session
      record out of thin air.
    * `#status = :open` — closing the session is the revocation, and it has to
      hold at the moment of the write, not at the moment of the read.
    * `#ttl > :now` — the wall-clock bound, read from the stored deadline rather
      than inferred from the row's continued existence (TTL deletion lags by up to
      about 48 hours).

    `claim_slot` adds the FOURTH conjunct and the increment, and is what
    distinguishes the two ways a ballot arrives:

    * A NEW ballot claims a slot: `ballot_count < ballot_cap`, then
      `ballot_count + 1`. Both attributes are written at creation; if either is
      somehow absent the comparison is false and the submission is refused, which
      is the direction to fail in.
    * A CORRECTION claims none — it upserts a record this device already owns, so
      it consumes nothing and the cap does not apply to it. It still takes this
      path, though, so that a correction is refused by the same authority a new
      ballot is: without it the correction path checked the session only at the
      READ, and a device could amend its vote after the facilitator closed the
      room. That asymmetry is the bug this argument exists to remove; the write is
      a bare `updated_at` touch whose only purpose is to carry the condition.
    """
    assignments = ['updated_at = :now']
    condition = ['attribute_exists(sk)', '#status = :open', '#ttl > :now_epoch']
    values: dict[str, Any] = {
        ':now': now.isoformat(),
        ':open': STATUS_OPEN,
        ':now_epoch': int(now.timestamp()),
    }
    if claim_slot:
        assignments.append('ballot_count = ballot_count + :one')
        condition.append('ballot_count < ballot_cap')
        # Added only on this branch: DynamoDB rejects an ExpressionAttributeValues
        # entry that no expression references.
        values[':one'] = 1

    try:
        _table().update_item(
            Key=session_key(session_id, workspace=workspace),
            UpdateExpression='SET ' + ', '.join(assignments),
            ConditionExpression=' AND '.join(condition),
            ExpressionAttributeNames={'#status': 'status', '#ttl': 'ttl'},
            ExpressionAttributeValues=values,
        )
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') == 'ConditionalCheckFailedException':
            return False
        logger.exception(f'Failed to claim a ballot slot on session {_session_ref(session_id)}: {e}')
        raise ServiceError('Failed to record the ballot') from e
    except Exception as e:
        logger.exception(f'Failed to claim a ballot slot on session {_session_ref(session_id)}: {e}')
        raise ServiceError('Failed to record the ballot') from e
    else:
        return True


class _RowIsGone(Exception):
    """The row a ballot names no longer exists.

    A module-private signal rather than a `NotFoundError`, because of the SHAPE the
    answer has to have. Every refusal in this module goes through `_refusal`, which
    emits `{'success': False, 'reason': ..., 'error': ...}`, and the ballot page
    dispatches on `reason` alone — `submitBallot` parses the body with
    `ballotRefusalSchema` and falls back to `unknown` when the field is absent, which
    renders as "try again in a moment".

    `NotFoundError` is rendered by the shared handler as `{'success': False, 'error':
    ...}` with NO `reason`, so raising one here answered the single case where the row
    is PERMANENTLY gone with the copy reserved for transient failures — exactly
    inverting the distinction `_row_condition_failed` exists to draw. Raised so the
    route can answer `_refusal(REASON_NOT_FOUND)`, whose translated copy states the
    fact rather than inviting a retry that cannot work.
    """


def _row_condition_failed(e: ClientError) -> bool:
    """Did the ROW's condition cancel this transaction, or did contention?

    A `TransactionCanceledException` IS NOT ONLY A FAILED CONDITION. DynamoDB
    cancels with the same exception for `TransactionConflict` (another in-flight
    transaction touching one of the same items), `ThrottlingError`,
    `ProvisionedThroughputExceeded` and `ValidationError`, and botocore does not
    auto-retry it — so all of them arrive here.

    `TransactionConflict` is the ORDINARY CASE in this handler, not a corner: a room
    of phones submitting at once is exactly what this feature is for, and every one
    of those ballots writes the same row record. Reading the exception as "the row is
    gone" would tell a phone that lost a race that the proposal no longer exists — a
    settled refusal, in place of the transient failure the page already retries.

    Read at the ROW's index specifically, because the ballot's own half carries no
    condition: a reason reported against it is not a fact about the row. A missing or
    short `CancellationReasons` answers False, so an unreadable cancellation is
    handled as the transient failure it might be rather than the fact it might not be.
    """
    return cancelled_by_condition(e, BALLOT_TRANSACT_ROW_INDEX)


def _write_ballot(
    row_id: str,
    ballot_id: str,
    session_id: str,
    axes: dict[str, int],
    note: str | None,
    display_name: str,
    now: datetime,
    workspace: 'WorkspaceScope | None',
) -> None:
    """Write one anonymous ballot and mark its ROW, in ONE transaction, on the board of ``workspace`` (None: the
    deployment's).

    The ballot lands on its own key, so a device correcting its vote replaces its
    own record and touches nobody else's — the same property that lets two
    signed-in reviewers save at the same moment without losing each other's
    numbers.

    THE ROW HALF IS WHY THIS IS A TRANSACTION RATHER THAN AN `update_item`. An
    anonymous ballot is a ballot: it is a durable decision record about the set of
    documents the row held when the room voted, and it is counted in the same
    aggregate a signed-in reviewer's is. So it has to do the same three things a
    signed-in save does, and all three are properties of the WRITE:

    * FREEZE THE COMPOSITION. `first_ballot_at` is what
      `projects_handler.api_recompose_prioritization_row` asserts the absence of.
      Without it, a row carrying nothing but real anonymous votes stayed
      recomposable, and those ballots would end up describing documents the room
      never saw — the invariant that route advertises as database-enforced, with
      a hole in it exactly where the votes are least attributable.
    * MOVE THE DELETE'S FENCE. `ballot_writes` is what
      `projects_handler._transact_delete_row` asserts has not changed since it
      enumerated the row's ballots. An anonymous ballot landing in that gap that
      did not move it left the delete free to commit — and leave that ballot
      orphaned, which is the #342 fault the fence exists to close.
    * ASSERT THE ROW STILL EXISTS. `_existing_row` is checked when the session is
      OPENED, which can be an hour before the room votes; `attribute_exists(sk)`
      on the write is what makes a ballot on a row deleted in between fail instead
      of resurrecting the row as a bare record.

    Every one of those names (the two attributes, the reason index, this row key's
    `ROW_SK_PREFIX`) is the `shared.prioritization_keys` definition `projects_handler`
    uses too, because a drifted name here would be a freeze that does not freeze and a
    fence that does not fence, with nothing failing loudly.

    A CORRECTION TAKES THIS PATH TOO, and stamps the same marks. `first_ballot_at`
    is `if_not_exists`, so a correction cannot move a freeze instant that a first
    ballot already recorded; `ballot_writes` DOES move, which is correct — it counts
    writes precisely so that a delete which enumerated the row's ballots before a
    correction landed is cancelled rather than committing over it.

    NO `ttl` IS EVER ASSIGNED HERE. The aggregates table expires anything carrying
    that attribute, and a ballot is a durable decision record: an expiring one
    would silently leave the team's score weeks after the meeting, with the
    reviewer count quietly falling.

    `voting_session` is stored because it is what makes a correction verifiable
    (see `_existing_ballot`) and because a ballot nobody's name is on should at
    least record which room cast it. `display_name` is stored only when the
    submitter gave one, and no read exposes it today.

    A CANCELLED TRANSACTION IS ANSWERED BY THE REASON, not by the exception.
    DynamoDB cancels for `TransactionConflict` and throttling as well as for a
    failed condition, so the two are answered differently and only one of them is
    retried:

    * A FAILED CONDITION ON THE ROW means the row is gone. Reported at once, since
      a deleted row does not come back, and raised as `_RowIsGone` so the route can
      answer `_refusal(REASON_NOT_FOUND)` — a body carrying the `reason` the page
      dispatches on. A `NotFoundError` here would render as `unknown`, i.e. "try
      again in a moment" about a row that is permanently gone.
    * ANYTHING ELSE IS TRANSIENT, and is re-attempted up to
      BALLOT_WRITE_ATTEMPTS times with a jittered backoff before it becomes a 500.
      A room of phones submitting at once all `ADD` to the one row record, so
      contention is the ORDINARY case here rather than a corner — and the voter
      cannot recover from a failure themselves: their cap slot is already claimed
      and the page's error panel offers no resubmit. Retrying is safe because the
      ballot's half is an upsert on this device's own key, so a repeated attempt
      cannot double-count a vote.
    """
    # `row_id`, the same attribute name the signed-in save stamps
    # (`BALLOT_STAMP_FIELDS` in `projects_handler`), because both write the same
    # kind of record and it is read back by one page.
    assignments = ['#row_id = :row_id', '#reviewer = :reviewer',
                   '#updated_at = :updated_at', '#voting_session = :voting_session']
    names = {
        '#row_id': 'row_id',
        '#reviewer': 'reviewer',
        '#updated_at': 'updated_at',
        '#voting_session': 'voting_session',
    }
    values: dict[str, Any] = {
        ':row_id': row_id,
        ':reviewer': f'{REVIEWER_KIND_ANON}:{ballot_id}',
        ':updated_at': now.isoformat(),
        ':voting_session': session_id,
    }
    for axis, value in axes.items():
        assignments.append(f'#{axis} = :{axis}')
        names[f'#{axis}'] = axis
        values[f':{axis}'] = value
    if note is not None:
        assignments.append('#notes = :notes')
        names['#notes'] = 'notes'
        values[':notes'] = note
    if display_name:
        assignments.append('#display_name = :display_name')
        names['#display_name'] = 'display_name'
        values[':display_name'] = display_name

    table = _table()
    transact_items: list[TransactWriteItemTypeDef] = [
        {'Update': {
            'TableName': table.name,
            # (8.00.00, G164) The ballots' own partition; a correction of a ballot cast before stays readable where it
            # was, this copy's fields read over it, until it is moved (shared/prioritization_ballots.py).
            'Key': {'pk': _ballot_pk(workspace), 'sk': _ballot_sk(row_id, ballot_id)},
            'UpdateExpression': 'SET ' + ', '.join(assignments),
            'ExpressionAttributeNames': names,
            'ExpressionAttributeValues': values,
        }},
        {'Update': {
            'TableName': table.name,
            'Key': {'pk': _board_pk(workspace), 'sk': f'{ROW_SK_PREFIX}{row_id}'},
            # `attribute_exists(sk)` on the ROW rather than on the ballot,
            # because `update_item` is an upsert: without it this would CREATE a
            # bare row record for a row somebody deleted.
            'ConditionExpression': 'attribute_exists(sk)',
            'UpdateExpression': (
                'SET #frozen_at = if_not_exists(#frozen_at, :now) '
                'ADD #ballot_writes :one'
            ),
            'ExpressionAttributeNames': {
                '#frozen_at': ROW_FROZEN_AT_FIELD,
                '#ballot_writes': ROW_BALLOT_WRITES_FIELD,
            },
            'ExpressionAttributeValues': {':now': now.isoformat(), ':one': 1},
        }},
    ]
    for attempt in range(BALLOT_WRITE_ATTEMPTS):
        try:
            table.meta.client.transact_write_items(TransactItems=transact_items)
        except ClientError as e:
            cancelled = (
                e.response.get('Error', {}).get('Code')
                == 'TransactionCanceledException'
            )
            if cancelled and _row_condition_failed(e):
                # The row's only condition is its existence, so this row went away
                # between the session being opened and the room voting. NOT RETRIED:
                # a deleted row does not come back, so re-attempting would spend the
                # request's time to reach the same answer. Nothing was written — a
                # transaction applies whole or not at all — so the slot this
                # submission claimed is spent, which is the honest direction: the cap
                # exists to bound writes, and refusing to record a ballot never lets
                # one past it.
                logger.warning(
                    f'An anonymous ballot named a row that no longer exists, on '
                    f'session {_session_ref(session_id)}. Nothing was written.'
                )
                raise _RowIsGone from e
            if cancelled and attempt + 1 < BALLOT_WRITE_ATTEMPTS:
                # A cancellation NO CONDITION CAUSED: contention on the row record,
                # throttling. Transient, and the ordinary case for the room this
                # feature is for — so it is re-attempted rather than reported, because
                # the caller's cap slot is already spent and the page offers the voter
                # no way to resubmit. Safe to repeat: the ballot's half is an upsert on
                # this device's own key.
                #
                # Jittered, so a room whose phones all conflicted does not re-collide
                # in lockstep having waited the same interval. Logged BEFORE the
                # sleep: the log records the decision to retry, and a reader timing
                # a slow submission should see the line at the moment the wait
                # began, not after it ended.
                delay = BALLOT_WRITE_BACKOFF_SECONDS * (2 ** attempt)
                logger.warning(
                    f'An anonymous ballot write was cancelled without a failed '
                    f'condition on session {_session_ref(session_id)}; retrying '
                    f'(attempt {attempt + 2} of {BALLOT_WRITE_ATTEMPTS}).'
                )
                time.sleep(delay * (0.5 + secrets.randbelow(500) / 1000))
                continue
            # Never echoes the note or the display name — both are submitter
            # content, and one of them is PII.
            logger.exception(
                f'Failed to write an anonymous ballot for session '
                f'{_session_ref(session_id)}: {e}'
            )
            raise ServiceError('Failed to record the ballot') from e
        except ApiError:
            raise
        except Exception as e:
            logger.exception(f'Failed to write an anonymous ballot for session {_session_ref(session_id)}: {e}')
            raise ServiceError('Failed to record the ballot') from e
        else:
            return
    # UNREACHABLE while BALLOT_WRITE_ATTEMPTS >= 1, and kept because falling out of
    # this loop is INDISTINGUISHABLE FROM SUCCESS: this function signals a written
    # ballot by returning None, so a bound of 0 would make `range` yield nothing, log
    # 'Recorded an anonymous ballot' and answer the device 200 having written nothing
    # at all — a silent false success on a public vote-recording write. The bound is a
    # tuning number, exactly the kind a later change lowers or reads from the
    # environment, so the assumption is stated as a raise rather than left to hold.
    # `test_the_constants_themselves` (test_ballots_handler_mutation.py) pins the bound
    # itself, the way `MAX_ROW_BALLOTS_PER_DELETE + 2 <= 100` pins the delete's
    # reservation; this is the guard for the case where it stops holding anyway.
    #
    # The refused submission's CAP SLOT IS ALREADY SPENT — `_hold_open_session`
    # claimed it before this function ran, and here that is EVERY ballot in the
    # room, not one unlucky device. Accepted for the same reason the `_RowIsGone`
    # branch accepts it: releasing races other claimers, and the cap must bound a
    # public route's writes even while the route itself is misconfigured. The cost
    # of this guard firing is a room whose session must be reopened, which is the
    # right price for never thanking a room for ballots that were not written.
    logger.error(
        'An anonymous ballot write made no attempt at all, which means '
        'BALLOT_WRITE_ATTEMPTS is not at least 1. Refusing rather than reporting a '
        'ballot that was never written.'
    )
    raise ServiceError('Failed to record the ballot')


def _reason_the_hold_was_refused(session_id: str, now: datetime, corrected: bool,
                                 workspace: 'WorkspaceScope | None') -> str:
    """Name why `_hold_open_session` refused a submission.

    The condition is the authority, and it does not say which conjunct failed.
    Re-read to name the reason: by now the session may have been closed, may have
    expired, or may be full, and the room deserves the right sentence.
    """
    refreshed = _load_session(session_id, workspace)
    if not refreshed:
        return REASON_NOT_FOUND
    state = _session_state(refreshed, now)
    if state != STATUS_OPEN:
        return state
    # It reads open, so the conjunct that refused is one the read cannot see —
    # the cap, which is the only conjunct a claiming submission has and a
    # correction does not. A correction reaching here would mean the session
    # was shut between the two calls and re-opened, which no route can do, so
    # it answers CLOSED: the fail-closed reading of a refusal nothing explains.
    return REASON_CAP_REACHED if not corrected else REASON_CLOSED


@app.post('/voting-sessions/<session_id>/submit')
@tracer.capture_method
def submit_ballot(session_id: str):
    """Record one anonymous ballot against the session's ROW. PUBLIC.

    The order of work is the point:

    1. VALIDATE the body before touching the table, so nothing malformed can
       consume a cap slot.
    2. READ the session, to answer with the reason a room can act on — closed,
       expired, no such session.
    3. Is this a CORRECTION? A device sending back an id it was given, on this
       session, upserts its own record and consumes no slot. This is what makes
       "one device, one ballot" true without cookies, accounts or fingerprinting.
    4. HOLD THE SESSION with the conditional write, which is the enforcement; the
       read in step 2 only supplied the wording. A new ballot claims a slot of the
       cap here; a correction claims none but is checked by the same condition, so
       neither can land after the room was closed.
    5. WRITE the ballot on its own key and hand the device its id.

    A failure between 4 and 5 loses a slot without recording a ballot, and answers
    500. That is the honest direction: the alternative (write first, count after)
    would let a flood past the cap, which is the whole thing the cap exists for. It
    is also why step 5 RETRIES a write cancelled by contention rather than reporting
    it — the slot is already spent by then and the page gives the voter no way to
    resubmit, so a conflict the room caused simply by voting together would otherwise
    cost a ballot AND its slot (see `_write_ballot`).

    A session whose row or project was deleted is refused with `REASON_GONE` (410)
    after step 2 — also when it is closed or expired, as `/config` answers — and a row that went away between steps 4 and 5 gets the same
    refusal, not a 500 and not a bare 404: the page dispatches on
    the reason, and this is a permanent fact rather than something to retry.

    The row id comes from the SESSION, never from the body — a public caller
    does not get to choose which proposal it is scoring.
    """
    validated_session = _validated_session_id(session_id)
    # A malformed link costs no database read (it is refused as not_found below);
    # its body is still checked, against the default setup. A well-formed one is
    # routed first (its board's setup, from the server's routing row), and a route
    # that leads nowhere is answered as an unknown session, after the body's check.
    routable, workspace = _routed_workspace(validated_session) if validated_session else (False, None)
    if routable:
        # A ballot on the deployment's board while M3's freeze stands, or on a board of the workspace the cut-over's
        # mark or the `default` slug's guard names: the retryable 503 (shared/deployment_freeze.py), before anything
        # is read or written; any other workspace's session goes on. After the move a deployment's session answers
        # as unknown already (`_routed_workspace`); a mark that cannot be read refuses it with the 503 here.
        deployment_freeze.refuse_row_routed(None if workspace is None else workspace.ws)
    setup_axes = _scoring_axes(workspace) if routable else axes_mod.default_axes()
    try:
        body = json_object_body(app)
        axes = _validated_axes(body, setup_axes)
        note = _validated_note(body.get('notes'))
    except ValidationError as e:
        # Answered as a REFUSAL rather than left to the shared `ValidationError`
        # handler, which returns 400 with a message and no `reason`. This page
        # reads only the reason, so every malformed ballot arrived as `unknown`
        # and was rendered as "try again in a moment" — advice that can never
        # work for a permanent failure. The validator's own message is carried
        # through for anyone reading the body directly; it names the field and
        # the bound, never the value.
        return _refusal(REASON_INVALID, e.message)
    display_name = _sanitized_text(body.get('display_name'), MAX_DISPLAY_NAME_LEN)

    item = _load_session(validated_session, workspace) if validated_session and routable else None
    if not item or not validated_session:
        return _refusal(REASON_NOT_FOUND)
    now = _now()
    state = _session_state(item, now)
    if state != STATUS_OPEN:
        # Gone before closed, as `/config` answers (5.35.03, e2e 5.35.02: a closed vote whose
        # row or project was deleted answered 409 `closed` here and 410 `gone` there). Asked
        # only on this refusal path; an open session's row is asserted by the ballot write.
        return _refusal(REASON_GONE if _session_target_gone(item, workspace) else state)
    if _project_gone(item.get('project_id'), workspace=workspace):
        return _refusal(REASON_GONE)

    row_id = _session_row_id(item)
    if not row_id:
        # Unreachable: `_session_state` above already reads a record naming no
        # usable row as CLOSED, which is what a session from the deployment before
        # this one — holding a `document_id` and no `row_id` — answers, and it is
        # answered with words both pages have. Kept as a belt-and-braces guard
        # because the alternative is writing a mis-split sort key that surfaces in
        # the aggregate as a phantom row, and because it must not silently become
        # reachable if that state test is ever relaxed.
        logger.error(f'Voting session {_session_ref(validated_session)} has no usable row_id')
        return _refusal(REASON_CLOSED)

    ballot_id = _existing_ballot(row_id, validated_session, body.get('ballot_id'), workspace)
    corrected = ballot_id is not None

    # BOTH paths pass through the conditional write, and that is the point: a
    # correction consumes no slot, but it must be refused by the same authority a
    # new ballot is. Checking the session only at the read above would let a device
    # amend its vote after the facilitator closed the room.
    if not _hold_open_session(validated_session, now, claim_slot=not corrected, workspace=workspace):
        return _refusal(_reason_the_hold_was_refused(validated_session, now, corrected, workspace))

    if ballot_id is None:
        ballot_id = _minted_ballot_id()

    try:
        _write_ballot(row_id, ballot_id, validated_session, axes, note, display_name,
                      now, workspace)
    except _RowIsGone:
        # The row went between the gone-check above and this write: answered with
        # the same `gone` reason. As a refusal rather than a raise, so the body
        # carries that reason — the page reads only the reason, and a bare error
        # renders as "try again in a moment" about a row that will never be back.
        return _refusal(REASON_GONE)

    # The ballot id is the device's own credential for correcting its vote, so it
    # is never logged; nor is the note or the display name.
    logger.info(
        f'Recorded an anonymous ballot on session {_session_ref(validated_session)} '
        f'(correction={corrected})'
    )
    return {
        'success': True,
        'ballot_id': ballot_id,
        'corrected': corrected,
        'row_title': _session_row_title(item),
    }


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource)


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    """Main Lambda handler."""
    return app.resolve(event, context)
