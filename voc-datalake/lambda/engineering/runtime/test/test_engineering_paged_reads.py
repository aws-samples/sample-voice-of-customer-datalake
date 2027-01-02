"""(8.00.00) read_file in pages, and run's bounded output with its whole stream in a file read_file pages."""
from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from engineering.runtime.harness import command_output
from engineering.runtime.harness.command_output import Outputs, head_and_tail, whole
from engineering.runtime.harness.read_pages import MAX_PAGE_BYTES, MAX_PAGE_LINES, page, page_arguments, page_note
from engineering.runtime.harness.tools import ToolBox
from engineering.runtime.test.harness_fakes import FakeRunner, World, opened, served_runner, world
from engineering.runtime.unit_runner import OUTPUT_PAGE_BYTES

LONG = ''.join(f'line {n}\n' for n in range(1, 2_501))


class TestPages:
    def test_a_page_stops_at_2000_lines_and_names_the_offset_to_read_on_from(self):
        shown = page(LONG)
        assert (shown.first, shown.last, shown.total, shown.why) == (1, MAX_PAGE_LINES, 2_500, 'lines')
        assert shown.text.endswith('line 2000\n')
        assert page_note(shown) == ('[read_file: Lines 1-2,000 of 2,500 shown (a page holds at most 2,000 lines). '
                                    'Read on with offset=2001.]')

    def test_a_page_stops_at_50_kb_first_when_the_lines_are_long(self):
        text = ('x' * 99 + '\n') * 1_000
        shown = page(text)
        assert (shown.last, shown.why) == (MAX_PAGE_BYTES // 100, 'bytes')
        assert len(shown.text.encode()) <= MAX_PAGE_BYTES
        assert page_note(shown) == ('[read_file: Lines 1-512 of 1,000 shown (a page holds at most 50 KB). '
                                    'Read on with offset=513.]')

    def test_reading_on_from_the_named_offset_reaches_the_end_and_says_so(self):
        shown = page(LONG, 2_001)
        assert (shown.first, shown.last, shown.why) == (2_001, 2_500, '')
        assert shown.text.startswith('line 2001\n')
        assert shown.text.endswith('line 2500\n')
        assert page_note(shown) == '[read_file: Lines 2,001-2,500 of 2,500: the end of the file.]'

    def test_a_limit_stops_the_page_and_says_it_was_yours(self):
        shown = page(LONG, 10, 5)
        assert (shown.first, shown.last, shown.text) == (10, 14, ''.join(f'line {n}\n' for n in range(10, 15)))
        assert page_note(shown) == '[read_file: Lines 10-14 of 2,500 shown (your limit). Read on with offset=15.]'

    @pytest.mark.parametrize(('text', 'offset', 'said'), [('a\nb\nc\n', 4, 'the file has 3 lines'),
                                                          ('a\nb\nc', 9, 'the file has 3 lines'),
                                                          ('one\n', 2, 'the file has 1 line'),
                                                          ('', 2, 'the file has 0 lines')],
                             ids=['past-the-last-line', 'far-past', 'one-line', 'empty'])
    def test_an_offset_past_the_end_is_refused_with_the_files_line_count(self, text, offset, said):
        with pytest.raises(ValueError, match=f'offset {offset} is past the end: {said}'):
            page(text, offset)

    def test_a_whole_file_read_from_its_first_line_is_its_text_as_it_is_with_no_note(self):
        for text in ('x = 1\r\ny = 2\r\n', 'no final newline', ''):
            shown = page(text)
            assert shown.text == text
            assert page_note(shown) == ''

    def test_a_line_longer_than_a_page_is_shown_cut_and_the_next_line_named(self):
        shown = page('a' * 60_000 + '\nb\n')
        assert shown.text == 'a' * MAX_PAGE_BYTES
        assert (shown.last, shown.long_line) == (1, 60_001)
        assert page_note(shown) == ('[read_file: Line 1 is 60,001 bytes, longer than a page: only its first 50 KB are '
                                    'shown. Lines 1-1 of 2 shown (a page holds at most 50 KB). Read on with '
                                    'offset=2.]')

    def test_the_arguments_default_to_the_first_page_and_a_limit_never_passes_a_page(self):
        assert page_arguments({}) == (1, MAX_PAGE_LINES)
        assert page_arguments({'offset': 7, 'limit': 9_000}) == (7, MAX_PAGE_LINES)
        for bad in ({'offset': 0}, {'offset': True}, {'offset': '3'}, {'limit': 0}, {'limit': 2.5}):
            with pytest.raises(ValueError, match=r'^(offset|limit) is a '):
                page_arguments(bad)


class TestReadFile:
    def test_a_long_file_is_read_a_page_at_a_time_the_note_outside_its_data_block(self, tmp_path):
        w = world(tmp_path)
        Path(w.checkout, 'src', 'big.py').write_text(LONG)
        first = w.session.tools.call('read_file', {'path': 'src/big.py'})
        fence = w.session.context.fence
        assert first.text.startswith(opened('file:src/big.py', fence))
        body, note = first.text.rsplit('\n', 1)
        assert body.endswith(f'<<<END DATA file:src/big.py {fence}>>>')
        assert 'line 2000\n' in body
        assert 'line 2001' not in body
        assert note == ('[read_file: Lines 1-2,000 of 2,500 shown (a page holds at most 2,000 lines). '
                        'Read on with offset=2001.]')
        second = w.session.tools.call('read_file', {'path': 'src/big.py', 'offset': 2_001, 'numbered': True})
        assert '  2001| line 2001\n' in second.text
        assert second.text.endswith('[read_file: Lines 2,001-2,500 of 2,500: the end of the file.]')

    def test_a_short_file_reads_as_it_always_did(self, tmp_path):
        w = world(tmp_path)
        read = w.session.tools.call('read_file', {'path': 'src/parse.py'})
        assert read.text.split('\n', 1)[1].rsplit('\n', 1)[0] == 'def parse(text):\n    return text.split()\n'

    def test_an_offset_past_the_end_is_refused_saying_how_many_lines_the_file_has(self, tmp_path):
        w = world(tmp_path)
        refused = w.session.tools.call('read_file', {'path': 'src/parse.py', 'offset': 3})
        assert refused.error
        assert refused.text == 'read_file refused: offset 3 is past the end: the file has 2 lines'

    @pytest.mark.parametrize('path', ['/etc/passwd', '../outside.txt', '.git/config'])
    def test_a_path_outside_the_checkout_keeps_its_refusal(self, tmp_path, path):
        w, tools, _ = paging_world(tmp_path, 'x\n')
        assert tools.call('read_file', {'path': path}).error
        assert w.session.tools.call('read_file', {'path': path}).error


@dataclass
class PagingRunner(FakeRunner):
    """A runner whose repository commands print ``stdout`` and page it as the real runner does (``page_bytes`` a
    page); ``reported``: the size it says the stream has (the runner's cap: more than it pages)."""

    stdout: str = ''
    page_bytes: int = 1_000
    reported: int = 0

    def run(self, argv: Sequence[str], *, timeout_seconds: int, repository_code: bool = True, network: bool = False,
            in_checkout: bool = True, on_wait: Callable[[], None] | None = None) -> dict[str, Any]:
        result = super().run(argv, timeout_seconds=timeout_seconds, repository_code=repository_code, network=network,
                             in_checkout=in_checkout, on_wait=on_wait)
        if not repository_code:
            return result
        return {**result, 'stdout_tail': self.stdout[-4_000:],
                'stdout_bytes': self.reported or len(self.stdout.encode()), 'stderr_bytes': 0, 'exec_id': 'e' * 32}

    def output(self, exec_id: str, stream: str, offset: int) -> dict[str, Any]:
        assert exec_id == 'e' * 32   # (the exec its run answered)
        data = self.stdout.encode() if stream == 'stdout' else b''
        chunk = data[offset:offset + self.page_bytes]
        end = offset + len(chunk)
        return {'text': chunk.decode(), 'end': end, 'more': end < len(data), 'bytes': self.reported or len(data)}


def paging_world(tmp_path: Path, stdout: str, **runner: Any) -> tuple[World, ToolBox, PagingRunner]:
    """A fixer's world on a ``PagingRunner`` printing ``stdout``, its outputs kept in its home."""
    w = world(tmp_path)
    paging = PagingRunner(stdout=stdout, **runner)
    w.session.context.runner = paging
    w.session.context.outputs_dir = os.path.join(w.home, '.voc', 'outputs')
    return w, ToolBox(w.session.context), paging


OUTPUT = ''.join(f'test {n} ok\n' for n in range(5_000))


class TestRunOutput:
    def test_a_long_output_shows_its_head_and_tail_the_bytes_dropped_and_the_file_that_holds_all_of_it(self, tmp_path):
        w, tools, _ = paging_world(tmp_path, OUTPUT)
        ran = tools.call('run', {'argv': ['pytest']})
        head, tail, dropped = head_and_tail(OUTPUT)
        assert len(head.encode()) + len(tail.encode()) + dropped == len(OUTPUT.encode())
        assert dropped > 0
        files = sorted(Path(w.home, '.voc', 'outputs').iterdir())
        assert len(files) == 1
        assert files[0].read_text() == OUTPUT
        assert (f'stdout: {len(OUTPUT.encode()):,} bytes, of which {dropped:,} in the middle are not shown. The whole '
                f'output is in {files[0]}: read it with read_file (that path, in pages: offset and limit).') in ran.text
        fence = w.session.context.fence
        assert opened('stdout:head', fence) in ran.text
        assert opened('stdout:tail', fence) in ran.text
        assert 'test 0 ok\n' in ran.text
        assert 'test 4999 ok' in ran.text
        assert 'test 2500 ok' not in ran.text

    def test_the_output_file_is_read_in_pages_like_a_checkout_file(self, tmp_path):
        w, tools, _ = paging_world(tmp_path, OUTPUT)
        tools.call('run', {'argv': ['pytest']})
        path = str(next(Path(w.home, '.voc', 'outputs').iterdir()))
        first = tools.call('read_file', {'path': path})
        assert not first.error
        assert first.text.startswith(opened(f'output:{os.path.basename(path)}', w.session.context.fence))
        assert first.text.endswith('[read_file: Lines 1-2,000 of 5,000 shown (a page holds at most 2,000 lines). '
                                   'Read on with offset=2001.]')
        last = tools.call('read_file', {'path': path, 'offset': 4_001})
        assert 'test 4999 ok' in last.text
        assert last.text.endswith('of 5,000: the end of the file.]')

    def test_a_short_output_is_shown_whole_and_no_file_is_written(self, tmp_path):
        w, tools, _ = paging_world(tmp_path, 'test 1 ok\n' * 400)
        ran = tools.call('run', {'argv': ['pytest']})
        assert opened('stdout', w.session.context.fence) in ran.text
        assert 'not shown' not in ran.text
        assert ran.text.count('test 1 ok') == 400
        assert not Path(w.home, '.voc', 'outputs').exists()

    def test_past_the_runners_cap_the_tail_is_the_streams_real_end(self, tmp_path):
        w, tools, _ = paging_world(tmp_path, OUTPUT, reported=20 * len(OUTPUT))
        ran = tools.call('run', {'argv': ['pytest']})
        assert f'stdout: {20 * len(OUTPUT):,} bytes' in ran.text
        assert '(its first 8 MB)' in ran.text
        assert ran.text.split(opened('stdout:tail', w.session.context.fence), 1)[1].startswith(f'\n{OUTPUT[-4_000:]}')

    def test_without_an_output_directory_it_says_the_whole_output_is_not_kept(self, tmp_path):
        w, _, _ = paging_world(tmp_path, OUTPUT)
        w.session.context.outputs_dir = ''
        ran = ToolBox(w.session.context).call('run', {'argv': ['pytest']})
        assert 'The whole output is not kept in this session.' in ran.text

    def test_a_runner_that_pages_nothing_keeps_the_tail_as_before(self, tmp_path):
        w = world(tmp_path)
        ran = w.session.tools.call('run', {'argv': ['pytest', '-q']})
        assert ran.text == '\n'.join(('exit code 0', w.session.context.data('stdout', '3 passed'),
                                      w.session.context.data('stderr', '')))

    def test_only_an_output_file_by_its_own_name_is_read_outside_the_checkout(self, tmp_path):
        w, tools, _ = paging_world(tmp_path, OUTPUT)
        tools.call('run', {'argv': ['pytest']})
        outputs = Path(w.home, '.voc', 'outputs')
        (outputs / 'notes.txt').write_text('not an output')
        secret = tmp_path / 'session.json'
        secret.write_text('{"SecretAccessKey": "x"}')
        planted = outputs / 'run-00000000000000000001-0000abcd-stdout.txt'
        planted.symlink_to(secret)
        for path in (str(outputs / 'notes.txt'), str(planted), str(outputs.parent / 'status.json')):
            assert tools.call('read_file', {'path': path}).error

    def test_only_the_newest_output_files_are_kept(self, tmp_path, monkeypatch):
        monkeypatch.setattr(command_output, 'MAX_OUTPUT_FILES', 2)
        outputs = Outputs(str(tmp_path / 'outputs'))
        paths = []
        for n in range(3):
            paths.append(outputs.save('stdout', f'run {n}'))
            time.sleep(0.002)   # (a name begins with its time in nanoseconds: the newest sorts last)
        assert sorted(str(path) for path in (tmp_path / 'outputs').iterdir()) == paths[1:]


#: A secret-shaped value the runner's masking must hide (named so no source line reads as a real key assignment).
_MASKED_VALUE = 'sk12345678abcdef'


def test_the_real_runner_pages_a_finished_commands_whole_stream_at_line_ends(tmp_path):
    with served_runner(tmp_path) as client:
        script = 'import sys\nfor n in range(20000): sys.stdout.write(f"row {n} api_key = ' + _MASKED_VALUE + '\\n")'
        result = client.run([sys.executable, '-c', script], timeout_seconds=60)
        expected = ''.join(f'row {n} api_key = {_MASKED_VALUE}\n' for n in range(20_000))
        assert result['stdout_bytes'] == len(expected) > OUTPUT_PAGE_BYTES
        first = client.output(result['exec_id'], 'stdout', 0)
        assert (first['more'], first['bytes']) == (True, len(expected))
        assert first['end'] <= OUTPUT_PAGE_BYTES
        assert first['text'].endswith('\n')
        text, capped = whole(client, result['exec_id'], 'stdout')
        assert not capped
        assert text.count('\n') == 20_000
        assert _MASKED_VALUE not in text   # (masked as a tail is)
        assert text.splitlines()[-1].startswith('row 19999 ')


#: A token-shaped value (fictional) and a private key's body line (fictional), for the pages' cut.
_TOKEN = 'ghp_' + 'Q' * 36
_KEY_LINE = 'M' * 64


@pytest.mark.parametrize('output', [
    ' ' * (OUTPUT_PAGE_BYTES - 10) + f'{_TOKEN} tail',
    'filler line\n' * ((OUTPUT_PAGE_BYTES - 600) // 12) + '-----BEGIN RSA PRIVATE KEY-----\n'
    + f'{_KEY_LINE}\n' * 40 + '-----END RSA PRIVATE KEY-----\ndone\n'],
    ids=['a-token-across-an-unbroken-page', 'a-key-across-a-line-end-cut'])
def test_a_page_never_splits_a_credential_so_each_page_scrubs_it_whole(tmp_path, output):
    """(8.00.00 fix: engineering-15) A page cut inside a credential left each part unscrubbed: a token across an
    unbroken 64 KB page, or a private key's lines after the line end a page stopped at."""
    from engineering.runtime.unit_runner import CommandJob
    (tmp_path / 'out.txt').write_text(output)
    job = CommandJob([sys.executable, '-c', 'import sys; sys.stdout.write(open("out.txt").read())'], str(tmp_path),
                     60)
    while job.result() is None:   # (ends by its 60 s timeout at the latest)
        time.sleep(0.05)
    texts, offset = [], 0
    while (page := job.output('stdout', offset)) is not None:
        texts.append(page['text'])
        offset = page['end']
        if not page['more']:
            break
    assert len(texts) == 2
    assert not [text for text in texts if _TOKEN[:10] in text or _KEY_LINE in text]


def test_a_credential_across_the_output_cap_is_dropped_not_served_cut_short(tmp_path, monkeypatch):
    """(REVIEW-3 engineering-01) The last page the cap allows was never moved back before a credential: the token's
    first characters, too short for the masking, were served."""
    from engineering.runtime import unit_runner
    from engineering.runtime.unit_runner import CommandJob
    monkeypatch.setattr(unit_runner, 'MAX_OUTPUT_BYTES', 200)
    (tmp_path / 'out.txt').write_text('x' * 180 + f' {_TOKEN} tail\n')
    job = CommandJob([sys.executable, '-c', 'import sys; sys.stdout.write(open("out.txt").read())'], str(tmp_path),
                     60)
    while job.result() is None:   # (ends by its 60 s timeout at the latest)
        time.sleep(0.05)
    page = job.output('stdout', 0)
    assert page is not None
    assert (page['text'], page['end'], page['more']) == ('x' * 180 + ' ', 181, False)
    again = job.output('stdout', page['end'])   # (asked on from there: the cap's page again, dropped)
    assert again is not None
    assert again['text'] == ''
