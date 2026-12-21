---
item: 7.625.00
test: voc-datalake/lambda/processor/test/test_large_message.py::test_an_item_past_the_limit_fails_its_record_and_stores_nothing
digest: 625eec90ae4df193c355ed15679211b613c5aeb135bd6164ab2b1742851367a2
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

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_large_message.py::test_an_item_past_the_limit_fails_its_record_and_stores_nothing
```



## Break

A write DynamoDB refuses for any reason is taken as already stored, so an item past the size limit is dropped unseen instead of failing its record.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1081,7 +1081,7 @@
         table_view(scope,feedback_table).put_item(item, ConditionExpression='attribute_not_exists(pk)')
     except ClientError as e:
         if not is_conditional_check_failure(e):
-            raise
+            return False
         logger.info(f"Feedback {item['feedback_id']} is already stored; not overwritten")
         return False
     logger.info(f"Wrote feedback {item['feedback_id']} to DynamoDB")
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py F               [100%]
voc-datalake/lambda/processor/test/test_large_message.py:155: in test_an_item_past_the_limit_fails_its_record_and_stores_nothing
E   assert ([], []) == ([True], [])
E     
E     At index 0 diff: [] != [True]
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_large_message.py::test_an_item_past_the_limit_fails_its_record_and_stores_nothing
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py .               [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py .               [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py .               [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

## Reasons

- **Tests the item.** An item past the limit fails its record and stores nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a write DynamoDB refuses for any reason is taken as already stored, so an item past the size limit is dropped unseen instead of failing its record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part A, the large message; voc-lead 12-21 15:02) at 956c28fc7 with 7.625.00's working tree.
- Recorded again by voc-eval/248 at 70aceb5cd for 7.626.00 (voc-mp-d restored the test under its name, voc-lead 12-21 19:18), on the break its 7.625.00 verdict named.
