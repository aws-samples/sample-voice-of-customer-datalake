---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_settings_model_check.py::test_an_audit_that_fails_starts_no_check
digest: acb67db60922450c37ed889044af171c509a010512f86e3af862cf4dbe5f2298
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_check.py::test_an_audit_that_fails_starts_no_check
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Reasons

1. **The test no longer runs as one case under this id.** On voc-mp-work (b737a8ada with 7.623.00's S2a, voc-mp-e's
   hand-over 12, applied, unstaged), S2a parametrises it over the audit row's failure, a `ClientError` and a
   botocore error (`[client-error]`, `[botocore-error]`), so the gate takes one case, not the bare id, and every check
   is false.
2. **Its claim stands in each case:** a failed audit starts no check. `[client-error]` is the old test exactly (the
   same `ClientError` on `PutItem`); `[botocore-error]` adds the endpoint failure.
3. **For voc-lead:** this id is left for `review-change --retire`, with voc-eval as the reviewer, and a case
   registered in its place. Its earlier record (pytest-f428fbee8473.md, voc-eval2/1) stands as it was.
