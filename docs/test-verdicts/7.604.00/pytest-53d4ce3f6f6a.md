---
item: 7.604.00
test: voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_a_record_stored_before_the_change_still_replays_its_item
digest: b0af5a44ab94b39db7f2fb59309ee167b4bcfdc5a6c9c2c4c132d0d39dfdf4b1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's (d) (12-15 18:05 "yes to (d)"; 18:21 "(2) yes: refuse messages queued before the erasure; after it, refuse only for a person's or item's erasure request, not a whole-source erase or reten…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_a_record_stored_before_the_change_still_replays_its_item
```



## Break

A record a release before stored (the item) is taken as an outcome.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1482,7 +1482,7 @@
 def _stored_item(answer: object) -> bool:
     """Whether an idempotency record's result is a processed item (a release before 7.604.00 stored it), not an
     outcome (``_write_processed``'s ``{status, ...}``)."""
-    return isinstance(answer, dict) and 'pk' in answer
+    return False  # voc-eval break
 
 
 def _write_processed(raw_record: dict, processed_item: dict | None, scope: WorkspaceScope | None) -> dict:
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py F         [100%]
voc-datalake/lambda/processor/test/test_idempotency_outcome.py:114: in test_a_record_stored_before_the_change_still_replays_its_item
E   AssertionError: assert {'feedback_id...scraper', ...} == {'status': 's...ack_id': 'f1'}
E     
E     Omitting 1 identical items, use -vv to show
E     Left contains 5 more items:
E     {'llm_metadata': {},
E      'original_text': 'This product is amazing! Great quality and fast shipping.',
E      'pk': 'SOURCE#webscraper',
E      'problem_summary': 'shipping praise',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/processor/test/test_idempotency_outcome.py::test_a_record_stored_before_the_change_still_replays_its_item
======================== 1 failed, 2 warnings in 0.76s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_idempotency_outcome.py .         [100%]
======================== 1 passed, 2 warnings in 0.71s =========================
```

## Reasons

- **Tests the item.** A record stored before the change still replays its item.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a record a release before stored (the item) is taken as an outcome), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
