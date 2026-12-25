"""The stream's copies of the server's rules, held to the server's (LOCKSTEP).

Since 8.00.00 the shared stores are split per workspace on every deployment, so the stream keeps no copy of a
sharing rule: its leftover module (lambda/stream/src/assistant/session/workspace-sharing.ts, kept until its last
importers go) reads no workspace row and refuses nothing. Its freeze reader's answers after the move are still the
server's."""
from __future__ import annotations

import re
from pathlib import Path

from shared import deployment_freeze

PLAN_STEP_RULE = Path(__file__).resolve().parents[2] / 'stream/src/assistant/session/workspace-sharing.ts'
# The stream's reader of the freeze and the move (slice D: its 409 after the move).
STREAM_FREEZE = Path(__file__).resolve().parents[2] / 'stream/src/assistant/runtime/deployment-freeze.ts'
# The server's reader of the freeze and the move, whose malformed mark's line the stream's copy says.
PYTHON_FREEZE = Path(__file__).resolve().parents[2] / 'shared/deployment_freeze.py'


def _ts_constant(source: str, name: str) -> str:
    match = re.search(rf"^(?:export )?const {name}(?:: [\w<>]+)? = ([^;]+);", source, re.MULTILINE)
    assert match is not None, name
    return match.group(1)


def _text(source: str, name: str) -> str:
    """A TS string constant's text, its pieces joined (single- or double-quoted: a sentence with an apostrophe)."""
    return ''.join(single or double for single, double in re.findall(r"'([^']*)'|\"([^\"]*)\"",
                                                                      _ts_constant(source, name)))


def test_the_streams_sharing_module_reads_no_workspace_and_refuses_nothing():
    source = PLAN_STEP_RULE.read_text('utf-8')
    for gone in ('readWorkspaceRow', 'SLUG_READ_ATTRIBUTES', 'DEPLOYMENT_RESOLVED', 'sharedRefused', 'refusalSentence'):
        assert gone not in source, gone
    assert "refusalIn: () => Promise.resolve(undefined)" in source


def test_the_streams_answer_after_the_move_is_the_servers():
    """A chat run naming no workspace after the move answers the server's 409 (deployment_freeze.py
    ``WorkspaceRequired``): its code and its sentence."""
    source = STREAM_FREEZE.read_text('utf-8')
    assert (_text(source, 'WORKSPACE_REQUIRED_CODE'), _text(source, 'WORKSPACE_REQUIRED_MESSAGE')) == (
        deployment_freeze.WORKSPACE_REQUIRED_CODE, deployment_freeze.WORKSPACE_REQUIRED_MESSAGE)


def test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container():
    """A malformed mark's log line (7.576.00): the stream says the server's sentence word for word, and both say it
    in one place only, the cache's first record of the move (``FreezeCache.state``; the stream's ``state``), never in
    a reader's answer (``move_state``; ``moveState``), so each container logs and counts it once. The behaviour is
    pinned on each side by its own test (test_deployment_freeze.py
    ``test_a_malformed_mark_is_not_logged_again_once_recorded``; deployment-freeze.test.ts "logged and counted once per
    container"); this holds the two copies to one sentence and one place."""
    source = STREAM_FREEZE.read_text('utf-8')
    assert _text(source, 'MARK_MALFORMED_LINE') == deployment_freeze._MARK_MALFORMED
    # each side says its line only in its cache's read: the stream's ``state`` (its ``countMalformed``, declared
    # before ``refusalOf``), Python's ``FreezeCache.state``
    for text, name, start, end in [
        (source, 'MARK_MALFORMED_LINE', 'async function state(', 'async function refusalOf('),
        (PYTHON_FREEZE.read_text('utf-8'), '_MARK_MALFORMED', '    def state(self)', '    def _moved(self)'),
    ]:
        uses = [found.start() for found in re.finditer(rf'\b{name}\b', text)]
        declared = text.index(f'{name}: Final') if name.startswith('_') else uses[0]
        said = [use for use in uses if use != declared]
        assert said, name
        assert all(text.index(start) < use < text.index(end) for use in said), name

