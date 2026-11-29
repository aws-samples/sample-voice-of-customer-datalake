---
item: 7.162.01
change: exemption all no-behaviour b6be158fcbb7
proposed_by: voc-lead-3h/gate-g1g2
reviewer: voc-eval/61
sha: 1f5d189d8
tree: 7908c08bed9973590d02dd8e2825d8f9471bbc49
---

## Reasons

Agreed. The staged change against 1f5d189d8 touches no product root: nothing under voc-datalake/lambda,
frontend/src or lib/stacks, only the stack baseline's version hashes. Its code is the roadmap gate's:
- `scripts/feature_gate/checks.py` with `gitio.staged_file`: a break file absent at the verdict's sha counts when
  git's index holds it as one regular file (mode 100644 or 100755) at that path;
- `scripts/feature_gate/resolve.py`: the CDK suite's command runs from voc-datalake with validate.sh's 30 s timeouts.

The rest is the gate's tests (test_cli.py, test_resolve.py, planted.py), docs/feature-tests/README.md, the CHANGELOG
and the versions. So no product suite has anything to run.

I checked it myself in a scratch tree holding the staged `scripts/` (equal to the tree above). With the gate's
`pytest.ini`, test_cli.py and test_resolve.py were 232 passed. Each of six breaks turned the named tests red at their
own assertions:
- the `staged_file` condition dropped from checks.py: `test_a_break_in_a_staged_file_the_sha_lacks_is_accepted` and
  `test_an_executable_staged_file_is_a_regular_file` (the accept refused, "nor in the index as a regular file");
- a link (120000) taken as a regular file: `test_a_staged_link_is_no_break_file`;
- the one-row check widened to any number of rows: `test_a_conflicted_index_entry_is_no_break_file`;
- the path check dropped: `test_an_index_row_of_another_path_is_no_break_file`;
- `staged_file` always true: `test_every_break_file_exists_at_the_verdicts_sha_or_in_the_index` and the link,
  conflict and other-path tests;
- the CDK branch dropped from resolve.py: `test_a_cdk_vitest_command_runs_from_the_cdk_folder` (the root command,
  not `cd voc-datalake && … --testTimeout 30000 --hookTimeout 30000`).

Restored byte for byte, the files were 232 passed again. The tests run git through a fake, so I also called
`gitio.staged_file` through the real `git ls-files --stage` on voc-mp-work. It answered true for a tracked file,
false for a directory, for a missing path and for a file only another release holds. The exemption's list of tests
matches what I ran, and `check` on the tree lists only this item's two records as open.
