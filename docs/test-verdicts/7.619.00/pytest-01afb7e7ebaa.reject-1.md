---
item: 7.619.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_every_writer_the_scan_cannot_read_has_its_run_time_test
digest: ea0ea25e8adb96941b5bb7dd8e19cd69a388dc3e18d3bc44947b679efc552a04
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_every_writer_the_scan_cannot_read_has_its_run_time_test
```

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (d127bfa7c with 7.619.00's hand-overs applied, unstaged), voc-mp-d's last hand-over of the series (12-20 11:09) renames it to `test_each_listed_writer_has_its_run_time_tests`. So nothing runs under this id and every check is false.
2. **Its rule is held under the new id**, registered under 7.619.00 (voc-mp-d): a writer the scan can't read has its run-time tests, and one the scan can read is in `WRITERS`. I record the new id on its own break with this hand-over's records.
3. **For voc-lead:** this id is left for `review-change --retire` (your 11:10). Its earlier record (voc-eval/248, 12-20) stands as it was.
