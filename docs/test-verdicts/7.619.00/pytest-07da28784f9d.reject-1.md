---
item: 7.619.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_builds_row_holds_only_fields_the_export_classifies
digest: ac11f6bad9a865596b7b9109db53ae584f75da2e91a79c8b78bd72e47b878543
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: 455e21bcbb5461c3b737b5f8cb2ee2ad3e282910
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_builds_row_holds_only_fields_the_export_classifies
```

## Reasons

1. **A record of this id can't stand.** On voc-mp-work (d127bfa7c with 7.619.00's hand-overs applied, unstaged), voc-mp-d's fourth 7.619.00 hand-over (12-20 09:39) parametrises `test_a_workspace_builds_row_holds_only_fields_the_export_classifies` over a plain build and a revision (`[False]`, `[True]`). The gate runs an entry as one test, so the bare id no longer names one. Its checks are all false as it stands.
2. **Its rule is held, a case at a time.** The `[True]` case, the revision, holds every field the plain build does, plus `revised_from_id` and `revision_feedback`. I record it on this record's own break (a workspace prototype version's pin form left unclassified) once it's registered.
3. **For voc-lead:** this bare id is left for `review-change --retire` (your 09:40). Its earlier record (voc-eval/248, 12-20) stands as it was.
