---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_the_reads_are_fresh_only_when_the_quota_re_read_says_so[True]
digest: 2daaa7d191806ef34cfd201da9d002b1d6455d4857c36eb12954266199aab66a
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_model_check.py::test_the_reads_are_fresh_only_when_the_quota_re_read_says_so[True]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (b737a8ada with 7.623.00's S2a, voc-mp-e's hand-over 12,
   applied, unstaged), `voc-datalake/lambda/shared/test/test_model_check.py` holds no `test_the_reads_are_fresh_only_when_the_quota_re_read_says_so`, so nothing runs
   under this id and every check is false.
2. **Why it was removed:** S2a's rulings (F3, S16-2; voc-lead's 12-21 07:12) changed the rule this test held. Its
   replacement is among S2a's new tests, registered under 7.623.00 and recorded there on its own break.
3. **For voc-lead:** this id is left for `review-change --retire`, with voc-eval as the reviewer. Its earlier record
   (pytest-70ed32aa1074.md, voc-eval2/1) stands as it was.
