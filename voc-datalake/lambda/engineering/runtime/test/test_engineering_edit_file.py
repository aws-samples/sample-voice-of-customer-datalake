"""(8.00.00) edit_file: an exact-replacement edit of one checkout file, with write_file's path rules."""
from __future__ import annotations

import json
import os
import stat
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from engineering.runtime.checkpoints import artifact_prefix
from engineering.runtime.harness.skills import SKILLS
from engineering.runtime.harness.tools import CODE_TOOLS, ToolBox, ToolResult, role_specs
from engineering.runtime.harness.transcript import Transcript, tool_kind
from engineering.runtime.interface import CODE_ROLES
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, World, world


def editing(tmp_path: Path) -> tuple[World, ToolBox]:
    """A fixer's world whose skill offers edit_file (its card's once the bundle is compiled; added here either way)."""
    w = world(tmp_path)
    fixer = SKILLS['fixer']
    skill = replace(fixer, tool_policy=tuple(dict.fromkeys((*fixer.tool_policy, 'edit_file'))))
    return w, ToolBox(w.session.context, skill)


def call(tools: ToolBox, path: str, old: str, new: str, **more: Any) -> ToolResult:
    return tools.call('edit_file', {'path': path, 'old_text': old, 'new_text': new, **more})


def test_a_unique_match_is_replaced_and_the_rest_of_the_file_kept(tmp_path):
    w, tools = editing(tmp_path)
    done = call(tools, 'src/parse.py', 'text.split()', "text.split(',')")
    assert not done.error
    assert done.text == 'replaced 1 place in src/parse.py; wrote 44 bytes'
    assert Path(w.checkout, 'src', 'parse.py').read_text() == "def parse(text):\n    return text.split(',')\n"


def test_text_that_is_not_in_the_file_is_refused_and_nothing_written(tmp_path):
    w, tools = editing(tmp_path)
    refused = call(tools, 'src/parse.py', 'text.splitlines()', 'x')
    assert refused.error
    assert refused.text.startswith('edit_file refused: old_text is not in src/parse.py: read the file again')
    assert Path(w.checkout, 'src', 'parse.py').read_text() == 'def parse(text):\n    return text.split()\n'


def test_text_found_several_times_is_refused_saying_how_many_without_replace_all(tmp_path):
    w, tools = editing(tmp_path)
    target = Path(w.checkout, 'src', 'flags.py')
    target.write_text('DEBUG = 1\nVERBOSE = 1\nTRACE = 1\n')
    refused = call(tools, 'src/flags.py', '= 1', '= 0')
    assert refused.error
    assert ('old_text appears 3 times in src/flags.py: give more of the text around the place you mean, so that it '
            'appears once, or set replace_all to replace all 3') in refused.text
    assert target.read_text() == 'DEBUG = 1\nVERBOSE = 1\nTRACE = 1\n'


def test_replace_all_replaces_every_place(tmp_path):
    w, tools = editing(tmp_path)
    target = Path(w.checkout, 'src', 'flags.py')
    target.write_text('DEBUG = 1\nVERBOSE = 1\nTRACE = 1\n')
    done = call(tools, 'src/flags.py', '= 1', '= 0', replace_all=True)
    assert done.text.startswith('replaced 3 places in src/flags.py')
    assert target.read_text() == 'DEBUG = 0\nVERBOSE = 0\nTRACE = 0\n'


def test_a_crlf_file_keeps_its_line_ends(tmp_path):
    w, tools = editing(tmp_path)
    target = Path(w.checkout, 'src', 'win.py')
    target.write_bytes(b'x = 1\r\ny = 2\r\n')
    done = call(tools, 'src/win.py', 'x = 1\ny = 2', 'x = 10\ny = 20\nz = 3')
    assert not done.error
    assert target.read_bytes() == b'x = 10\r\ny = 20\r\nz = 3\r\n'


@pytest.mark.parametrize('path', ['../outside.py', '/etc/passwd', '.git/config', 'src/linked.py', 'src/hard.py',
                                  'src/missing.py'],
                         ids=['parent', 'absolute', 'git', 'symlink', 'hard-link', 'missing'])
def test_a_path_write_file_refuses_is_refused_and_nothing_outside_changes(tmp_path, path):
    w, tools = editing(tmp_path)
    outside = tmp_path / 'outside.py'
    outside.write_text('secret = 1\n')
    Path(w.checkout, 'src', 'linked.py').symlink_to(outside)
    os.link(outside, Path(w.checkout, 'src', 'hard.py'))
    refused = call(tools, path, 'secret = 1', 'secret = 2')
    assert refused.error
    assert refused.text.startswith('edit_file refused:')
    assert outside.read_text() == 'secret = 1\n'


def test_an_executable_file_stays_executable_and_a_file_not_utf8_is_refused(tmp_path):
    w, tools = editing(tmp_path)
    script = Path(w.checkout, 'run.sh')
    script.write_text('#!/bin/sh\necho one\n')
    script.chmod(0o755)
    assert not call(tools, 'run.sh', 'echo one', 'echo two').error
    assert script.read_text() == '#!/bin/sh\necho two\n'
    assert stat.S_IMODE(script.stat().st_mode) & 0o111
    blob = Path(w.checkout, 'logo.bin')
    blob.write_bytes(b'\x89PNG\xff\xfe x = 1')
    refused = call(tools, 'logo.bin', 'x = 1', 'x = 2')
    assert refused.error
    assert 'is not UTF-8 text' in refused.text
    assert blob.read_bytes() == b'\x89PNG\xff\xfe x = 1'


@pytest.mark.parametrize(('arguments', 'said'), [({'old_text': ''}, 'old_text must be'),
                                                 ({'new_text': 3}, 'new_text must be a string'),
                                                 ({'replace_all': 'yes'}, 'replace_all is true or false'),
                                                 ({'new_text': 'text.split()'}, 'nothing would change')],
                         ids=['empty-old', 'new-not-text', 'replace-all-not-bool', 'same'])
def test_arguments_off_their_shape_are_refused(tmp_path, arguments, said):
    _, tools = editing(tmp_path)
    refused = tools.call('edit_file', {'path': 'src/parse.py', 'old_text': 'text.split()', 'new_text': 'x',
                                       **arguments})
    assert refused.error
    assert said in refused.text


def test_an_edit_is_recorded_in_the_transcript_as_a_write_is(tmp_path):
    w, tools = editing(tmp_path)
    prefix = artifact_prefix(RUN_ID, 'fixer-1', HARNESS_COMMIT, 1, 'transcripts')
    w.session.context.transcript = Transcript(w.store, prefix)
    call(tools, 'src/parse.py', 'text.split()', 'text.split(None)')
    tools.call('write_file', {'path': 'src/new.py', 'text': 'x = 1\n'})
    assert w.session.context.transcript.flush() is not None
    events = [json.loads(line) for key, body in sorted(w.store.objects.items()) if key.startswith(prefix)
              for line in body.splitlines()]
    calls = [event for event in events if event['kind'] == 'tool_call']
    assert [(event['tool'], event['tool_kind']) for event in calls] == [('edit_file', 'edit'), ('write_file', 'edit')]
    assert calls[0]['input']['path'] == 'src/parse.py'
    assert tool_kind('edit_file') == tool_kind('write_file') == 'edit'


def test_edit_file_is_for_the_roles_that_may_write_files_and_no_other():
    assert 'edit_file' in {spec.name for spec in CODE_TOOLS}
    for role in SKILLS:
        offered = {spec.name for spec in role_specs(role)}
        assert ('edit_file' in offered) == ('write_file' in offered) == (role in CODE_ROLES)


def test_an_agent_that_writes_no_code_cannot_edit_a_file(tmp_path):
    w = world(tmp_path, role='committer')
    assert w.session.tools.call('edit_file', {'path': 'src/parse.py', 'old_text': 'text', 'new_text': 'x'}).error
    assert Path(w.checkout, 'src', 'parse.py').read_text() == 'def parse(text):\n    return text.split()\n'
