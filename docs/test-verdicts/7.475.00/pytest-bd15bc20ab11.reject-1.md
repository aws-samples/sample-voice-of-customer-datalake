---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
digest: 84130102f20710710bd3f8f8d6d7d6ae11bf7d4aa3cd3a9a836257c3349cea45
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
```

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (2038bc33e with 7.615.00 applied, unstaged),
   `feature_gate.py check` says no test `test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed` runs in its file, so nothing can run under this id and every check
   is false.
2. **The rule it pinned changed by the owner's answer of 12-18 07:35, through the Mac VoC's 07:24: "yes only in the workspace not in default": a workspace other than default now clears one whole source of its own, and default's whole source is started from inside default (7.615.00, voc-mp-d's d382c9b20 and d7510bee3).** The test is renamed and widened by 7.615.00 to `test_a_workspaces_own_csv_upload_of_the_source_is_deleted_not_listed` (its `[default]` case is this test's rule).
3. **For voc-lead:** this id is left for `review-change --retire` (voc-lead's 16:08), as the gate has no rename.
   Its earlier record (pytest-bd15bc20ab11.md, voc-eval2/1) stands as it was.
