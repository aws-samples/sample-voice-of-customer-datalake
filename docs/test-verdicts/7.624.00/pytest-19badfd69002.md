---
item: 7.624.00
test: voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check
digest: c2b07a6ee1db774eb4112da02d0db1f40676065abf45bb05ae0d23b7314897d8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check
```



## Break

The idempotency layer is skipped: every delivery runs the body, so a redelivery within the hour is answered by the duplicate check instead of the first outcome's replay.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1625,7 +1625,7 @@
             ran.append(True)
         return _process_and_write(raw_record, scope)
 
-    return _inner(raw_record=raw_record, idempotency_key=idempotency_key)
+    return _process_and_write(raw_record, scope)
 
 
 # Main Lambda handler (SQS); the decorator stack lives in `shared.batch`.
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py F       [100%]
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py:26: in test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check
E   AssertionError: assert ('success', T...icate'}, 1, 1) == ('success', T...d306f'}, 1, 1)
E     
E     At index 2 diff: {'status': 'skipped', 'reason': 'duplicate'} != {'status': 'success', 'feedback_id': '00a2a156b69be65dc4f2bb5d248d306f'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py .       [100%]
======================== 1 passed, 2 warnings in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py .       [100%]
======================== 1 passed, 2 warnings in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py .       [100%]
======================== 1 passed, 2 warnings in 0.77s =========================
```

## Reasons

- **Tests the item.** Within the hour the idempotency layer answers it before the duplicate check.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the idempotency layer is skipped: every delivery runs the body, so a redelivery within the hour is answered by the duplicate check instead of the first outcome's replay), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's fix of my reject, 12-21 11:00, the name kept) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
