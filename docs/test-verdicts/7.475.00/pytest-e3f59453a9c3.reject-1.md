---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
digest: a158eef63ed2280f7c99eee5bfa21f50a1e92dc2b247c5407100b271f849051d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
```

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (2038bc33e with 7.615.00 applied, unstaged),
   `feature_gate.py check` says no test `test_another_workspace_m2_named_is_refused_by_its_slug` runs in its file, so nothing can run under this id and every check
   is false.
2. **The rule it pinned changed by the owner's answer of 12-18 07:35, through the Mac VoC's 07:24: "yes only in the workspace not in default": a workspace other than default now clears one whole source of its own, and default's whole source is started from inside default (7.615.00, voc-mp-d's d382c9b20 and d7510bee3).** The test is a workspace M2 named is now its own, not refused: 7.615.00's `test_another_workspace_m2_named_is_still_not_default` and `test_another_workspace_never_clears_defaults_source` hold what stays (never default's source).
3. **For voc-lead:** this id is left for `review-change --retire` (voc-lead's 16:08), as the gate has no rename.
   Its earlier record (pytest-e3f59453a9c3.md, voc-eval2/1) stands as it was.
