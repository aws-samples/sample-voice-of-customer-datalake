---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
digest: 0d74319c1ea4edaf7c54dbde2923f32c025e624c019cc71750e5ea189d2e507c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 393644153e2db94805095fa4333268739193cf39
tree: 0e7c2dbb07485f984dc15893204b9c37500e7f76
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (393644153 with voc-mp-g's top-level check patch applied, unstaged) at 393644153e2db94805095fa4333268739193cf39 (tree 0e7c2dbb), the gate's own pinned command. The author's tree was not edited.

## Break

The Radar's row loop goes back to the nested check alone (`nested_scrubbed`), as on 393644153. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -604,2 +604,2 @@
-            row, refused = row_scrubbed(item)
-            rows.append(Row(row, {**here, 'start': key(item, TABLE_KEY)}, {SETTINGS_REFUSED: refused} if refused else {}))
+            row, refused = nested_scrubbed(item)
+            rows.append(Row(row, {**here, 'start': key(item, TABLE_KEY)}, {SETTINGS_REFUSED: refused} if refused else {}))
```

## Red

```
_ test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py:114: in test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
    assert (sorted(last), 'top-level-not-for-export' in json.dumps(rows),
E   AssertionError: assert (['access_tok...sk'], True, 1) == (['outcome', ...k'], False, 3)
E     
E     At index 0 diff: ['access_token', 'outcome', 'pk', 'session_id', 'sk'] != ['outcome', 'pk', 'sk']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (a workspace's export: its settings and Radar rows checked whole)'s rules, the one the break above breaks (the Radar's row loop goes back to the nested check alone (`nested_scrubbed`), as on 393644153).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its assert of the kept names, the canary's absence and the count fails: `access_token` and `session_id` kept, the canary present, the count 1 for 3.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
