---
item: 7.627.00
test: voc-datalake/lambda/shared/test/test_check_test_imports.py::test_an_api_test_importing_an_api_module_through_api_is_refused[from api.metrics_handler import _matches_query\n]
digest: 53780c76679bd6be63c9f2ccc65eded6166526976d815c1319317034fb773662
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-e
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
tree: 32163662db73adc1cc7b9c3ea9cd2532d3538895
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_check_test_imports.py::test_an_api_test_importing_an_api_module_through_api_is_refused[from api.metrics_handler import _matches_query\n]'
```

## Reasons

- **A test of a repo check, which no product line decides.** It runs `voc-datalake/scripts/check_test_imports.py` (7.627.00's test-import check) over sources it writes itself. The gate holds that script outside product code ("voc-datalake/lambda, frontend/src, lib, plugins, the operator scripts; tests, test support and fixtures excluded").
  - **What I ran:** a break in the script, in a scratch tree on 7.627.00's working tree. It was red at the test's own assertion and green 3/3 after the restore.
  - **What `accept` did:** refused the break as not product code.
- **The same kind as the network guard's 8 tests,** which voc-eval2 rejected and voc-lead retired this evening: a guard on the tests themselves, run in every validate.
- **It stays in its file and runs in every validate.** For voc-lead's retire.
