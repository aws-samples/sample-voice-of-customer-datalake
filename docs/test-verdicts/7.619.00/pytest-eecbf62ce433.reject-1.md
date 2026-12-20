---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[autofill_prfaq_questions]
digest: d72392aba70243212006941cc6ea5401b7ed95b92cfcc127952b738b2bc6ea1d
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: f4e0c9ce34af67a8e87a7069d11bfafcfe9aca87
tree: 0ab493ebbac0b7376e22878275023a5532812839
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[autofill_prfaq_questions]'
```

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (f4e0c9ce3 with 7.620.00's hand-overs applied, unstaged), voc-mp-d's third 7.620.00 hand-over parametrises `test_empty_wizard_filters_read_the_projects_saved_ones` over the wizard's empty filters (`[sent0-…]`, `[sent1-…]`). So nothing runs under this id and every check is false.
2. **Its rule is held by the parametrised cases,** each the same check: wizard filters that send nothing read the project's saved ones. Whichever is registered I record on its own break.
3. **For voc-lead:** this id is left for `review-change --retire` (your 18:46). Its earlier record (voc-eval/248, 12-20) stands as it was.
