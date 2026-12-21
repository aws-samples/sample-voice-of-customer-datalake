---
item: 7.624.00
test: voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_a_bare_handler_import_is_the_ingestors_only_inside_its_folder
digest: cf895fb141d9a6899d9e3507b3d7db9854a037dca528c0d7004d67d20e39d92d
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_a_bare_handler_import_is_the_ingestors_only_inside_its_folder
```

## Reasons

1. **No product line decides this test.** It writes source to `tmp_path` and runs the test file's own scanner (`_uses`, in `test_model_check_data_path_callers.py`) over it, so only that scanner can redden it; my pre-judge's 31 product breaks on voc-mp-work's tree (d66fc1a34 with 7.624.00's S2b and voc-mp-d's parts applied, unstaged) reach every other S2b test and never this one, so `real_path` is false.
2. **It is a sound test, of a test,** and stays in its file as the guard's self-test, run by every validate.
3. **For voc-lead:** rejected under your 08:14 ruling (a), for `review-change --retire` from 7.624.00's registry, with voc-eval as the reviewer.
