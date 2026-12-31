"""scripts/workspaces/reviewed_run.py: a reviewed operator run's gate (M4: the discard, the cleanup,
expire_processed.py). Each refusal is its own case, so a break of one check is red at its own assertion."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from shared.legal_basis import MAX_LEGAL_BASIS_CHARS
from shared.test.repo_paths import load_module_from_path, repo_root

rr = load_module_from_path('reviewed_run', repo_root() / 'scripts' / 'workspaces' / 'reviewed_run.py')

COMMAND = 'discard'
TARGET = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BASIS = 'The controller abandons a copy it made; its own data stays in the deployment.'


def _dry_run(tmp_path: Path, **report: object) -> Path:
    path = tmp_path / 'discard-report.json'
    rr.write_report(path, {'families': {'feedback': 3}, **report}, command=COMMAND, target=TARGET)
    return path


def _digest(path: Path) -> str:
    sidecar = path.with_name(path.name + rr.DIGEST_SUFFIX)
    return sidecar.read_text(encoding='utf-8').strip() if sidecar.is_file() else ''


def _apply(path: Path, **overrides: object) -> Any:
    """``check_apply``'s answer (the script is loaded by path, so its types are not known here); the reviewed sha256
    the ticket records is the report's own unless overridden."""
    arguments = {'command': COMMAND, 'target': TARGET, 'reviewer': 'CR-1234', 'operator': 'Avery',
                 'legal_basis': BASIS, 'reviewed_sha256': _digest(path), **overrides}
    return rr.check_apply(path, **arguments)


class TestTheDryRun:
    def test_it_writes_the_report_and_its_sha256_beside_it(self, tmp_path):
        path = _dry_run(tmp_path)

        written = (tmp_path / 'discard-report.json.sha256').read_text(encoding='utf-8').strip()

        assert written == rr.report_digest(path.read_bytes())

    @pytest.mark.parametrize('there', ['report', 'sha256'])
    def test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over(self, tmp_path,
                                                                                                 there):
        path = tmp_path / 'discard-report.json'
        existing = path if there == 'report' else path.with_name(path.name + rr.DIGEST_SUFFIX)
        existing.write_text('a reviewed report', encoding='utf-8')

        with pytest.raises(FileExistsError):
            rr.write_report(path, {'families': {'feedback': 3}}, command=COMMAND, target=TARGET)
        assert existing.read_text(encoding='utf-8') == 'a reviewed report'
        # 8.00.00 review (workspace-11): the refused run leaves no file of its own behind, so the next dry run is
        # refused only by the file that was there
        assert sorted(entry.name for entry in tmp_path.iterdir()) == [existing.name]

    def test_a_dry_run_never_writes_through_a_link_at_its_report_path(self, tmp_path):
        target = tmp_path / 'elsewhere.json'
        target.write_text('not the report', encoding='utf-8')
        path = tmp_path / 'discard-report.json'
        path.symlink_to(target)

        # O_EXCL refuses any name already there, a link too (O_NOFOLLOW is its second wall: one never followed).
        with pytest.raises(FileExistsError):
            rr.write_report(path, {'families': {'feedback': 3}}, command=COMMAND, target=TARGET)
        assert target.read_text(encoding='utf-8') == 'not the report'

    def test_the_same_report_hashes_the_same_whatever_its_keys_order(self, tmp_path):
        one = rr.write_report(tmp_path / 'a.json', {'b': 1, 'a': 2}, command=COMMAND, target=TARGET)
        two = rr.write_report(tmp_path / 'b.json', {'a': 2, 'b': 1}, command=COMMAND, target=TARGET)

        assert one == two


class TestTheApply:
    def test_a_reviewed_apply_is_taken(self, tmp_path):
        applied = _apply(_dry_run(tmp_path))

        assert (applied.reviewer, applied.operator, applied.legal_basis) == ('CR-1234', 'Avery', BASIS)

    def test_no_dry_run_is_refused(self, tmp_path):
        with pytest.raises(rr.ApplyRefused, match='run the dry run first'):
            _apply(tmp_path / 'none.json')

    def test_a_report_changed_since_its_dry_run_is_refused(self, tmp_path):
        path = _dry_run(tmp_path)
        path.write_text(path.read_text(encoding='utf-8').replace('3', '2'), encoding='utf-8')

        with pytest.raises(rr.ApplyRefused, match='changed since its dry run'):
            _apply(path)

    def test_a_report_rewritten_with_its_sha256_file_is_refused_by_the_reviewed_sha256(self, tmp_path):
        path = _dry_run(tmp_path)
        reviewed = _digest(path)
        path.unlink()
        path.with_name(path.name + rr.DIGEST_SUFFIX).unlink()
        rr.write_report(path, {'families': {'feedback': 9}}, command=COMMAND, target=TARGET)  # agrees with itself

        with pytest.raises(rr.ApplyRefused, match='--report-sha256'):
            _apply(path, reviewed_sha256=reviewed)

    @pytest.mark.parametrize('given', [None, '', 'a' * 64])
    def test_an_apply_naming_no_reviewed_sha256_or_another_is_refused(self, tmp_path, given):
        with pytest.raises(rr.ApplyRefused, match='--report-sha256'):
            _apply(_dry_run(tmp_path), reviewed_sha256=given)

    @pytest.mark.parametrize('upper', ['ticket', 'file', 'both'])
    def test_the_sha256_is_compared_in_either_case_on_both_sides(self, tmp_path, upper):
        path = _dry_run(tmp_path)
        digest = _digest(path)
        if upper in ('file', 'both'):
            path.with_name(path.name + rr.DIGEST_SUFFIX).write_text(digest.upper() + '\n', encoding='utf-8')
        given = digest.upper() if upper in ('ticket', 'both') else digest

        assert _apply(path, reviewed_sha256=given).report_sha256 == digest

    def test_another_commands_report_is_refused(self, tmp_path):
        path = tmp_path / 'r.json'
        rr.write_report(path, {}, command='cleanup', target=TARGET)

        with pytest.raises(rr.ApplyRefused, match='not the dry run of discard'):
            _apply(path)

    def test_another_targets_report_is_refused(self, tmp_path):
        path = tmp_path / 'r.json'
        rr.write_report(path, {}, command=COMMAND, target='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')

        with pytest.raises(rr.ApplyRefused, match='not the dry run of discard'):
            _apply(path)

    def test_the_operator_as_their_own_reviewer_is_refused(self, tmp_path):
        with pytest.raises(rr.ApplyRefused, match='not the operator'):
            _apply(_dry_run(tmp_path), reviewer='  avery ')

    def test_no_reviewer_is_refused(self, tmp_path):
        with pytest.raises(rr.ApplyRefused, match='second person'):
            _apply(_dry_run(tmp_path), reviewer=None)

    def test_no_operator_is_refused(self, tmp_path):
        # The operator is the caller's AWS identity (STS), never a flag: the refusal says to check the session.
        with pytest.raises(rr.ApplyRefused, match=r"caller's identity could not be read \(STS\)"):
            _apply(_dry_run(tmp_path), operator='')

    def test_no_legal_basis_is_refused(self, tmp_path):
        with pytest.raises(rr.ApplyRefused, match='--legal-basis'):
            _apply(_dry_run(tmp_path), legal_basis='   ')

    def test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit(self, tmp_path):
        with pytest.raises(rr.ApplyRefused, match='at most'):
            _apply(_dry_run(tmp_path), legal_basis='x' * (MAX_LEGAL_BASIS_CHARS + 1))

    @pytest.mark.parametrize('reviewer', ['Blake Doe', 'blake', 'cr-1234', 'CR 1234'])
    def test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows(self, tmp_path, reviewer):
        with pytest.raises(rr.ApplyRefused, match="the review's ticket id"):
            _apply(_dry_run(tmp_path), reviewer=reviewer)


def test_the_run_record_keeps_the_digest_and_the_people_never_the_report(tmp_path):
    path = _dry_run(tmp_path, families={'feedback': 3, 'secret_partition': 1})

    record = rr.run_record(_apply(path))

    assert set(record) == {'report_sha256', 'reviewer', 'operator', 'legal_basis'}
    assert 'secret_partition' not in str(record)
