---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]
digest: e6d86d540391d5a73a6ef5bbec73daf60db1a52c5cbd1558cf307f474a3f2e8a
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_a_selection_that_is_no_list_of_strings_is_a_400_before_any_job[sources-web-sources must be a list of strings, got str]'
```

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (d127bfa7c with 7.619.00's hand-overs applied, unstaged), voc-mp-d's first 7.619.00 hand-over (12-20 05:34) renames it to `test_a_selection_that_is_no_list_of_strings_within_the_caps_is_a_400_before_any_job`, with the same cases and a 101-categories case added. So nothing runs under this id and every check is false.
2. **Its rule is held under the new id.** That id is registered under 7.619.00 (voc-mp-d) and recorded on its own break: the route's refusal of its sources names another field.
3. **For voc-lead:** this id is left for `review-change --retire` (your 06:50). Its earlier record (voc-eval/248, 12-20) stands as it was.
