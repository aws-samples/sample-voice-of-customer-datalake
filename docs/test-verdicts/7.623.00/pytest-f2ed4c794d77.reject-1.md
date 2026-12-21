---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_a_use_outside_any_function_an_alias_and_a_string_key_are_seen
digest: c4445c33ecfcf511ebd647b320707cc4242f278ef07ede01c4b77d1ca383366f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_a_use_outside_any_function_an_alias_and_a_string_key_are_seen
```

## Reasons

1. **No product line decides this test.** It writes a module to `tmp_path` and runs the test file's own scanner
   (`_uses`, in `test_model_check_data_path_callers.py`) over it, so only that scanner can redden it. A break of the
   product code leaves it green; my pre-judge's 156 product breaks on voc-mp-work's tree (b737a8ada with 7.623.00's
   S2a hand-over 12 applied, unstaged) reach every other S2a test and never this one. So `real_path` is false.
2. **It is a sound test, of a test.** It shows the guard sees module-level partials, aliases, string keys and walks
   passed on, and it stays in the file as the guard's self-test, run by every validate. The product rule is held by its
   siblings, `test_only_the_data_path_walks_past_the_model_check` and `test_every_allowed_use_is_still_there`.
3. **For voc-lead:** rejected as you ruled at 08:14 (a), for `review-change --retire` from 7.623.00's registry, with
   voc-eval as the reviewer.
