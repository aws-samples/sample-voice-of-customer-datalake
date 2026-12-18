---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
digest: aa3912213c5de377c0644b08deb2a7a0f29f2a394a3745a84608466bbf39c788
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
@@ -624,2 +624,2 @@
-            row, refused = row_scrubbed(item)
-            rows.append(Row(row, {**here, 'start': key(item, TABLE_KEY)}, {SETTINGS_REFUSED: refused} if refused else {}))
+            row, refused = nested_scrubbed(item)
+            rows.append(Row(row, {**here, 'start': key(item, TABLE_KEY)}, {SETTINGS_REFUSED: refused} if refused else {}))
```

## Red

```
_ test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py:155: in test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
    assert (sorted(last), 'top-level-not-for-export' in json.dumps(rows),
E   AssertionError: assert (['access_tok...sk'], True, 1) == (['outcome', ...k'], False, 3)
E     
E     At index 0 diff: ['access_token', 'outcome', 'pk', 'session_id', 'sk'] != ['outcome', 'pk', 'sk']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
============================== 1 failed in 0.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.88s ===============================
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
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
