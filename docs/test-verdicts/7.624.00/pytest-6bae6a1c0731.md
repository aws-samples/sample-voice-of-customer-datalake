---
item: 7.624.00
test: voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_a_review_sent_again_is_stored_once_and_enriched_once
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_a_review_sent_again_is_stored_once_and_enriched_once
```



## Break

A review the duplicate check found is answered as a success, as if it were stored and enriched again, not as a skipped duplicate.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1516,7 +1516,7 @@
     stored item's): a refusal raises ``_ErasedMeanwhile`` (``_processed`` answers it), so it is never stored."""
     if processed_item is None:
         _link_skipped(raw_record, scope)
-        return {"status": "skipped", "reason": "duplicate"}
+        return {"status": "success", "reason": "duplicate"}
     refused = _erased_check(raw_record, processed_item, scope).refused
     if refused is not None:
         raise _ErasedMeanwhile(refused)
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py F       [100%]
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py:15: in test_a_review_sent_again_is_stored_once_and_enriched_once
E   AssertionError: assert ('success', {...icate'}, 1, 1) == ('success', {...icate'}, 1, 1)
E     
E     At index 1 diff: {'status': 'success', 'reason': 'duplicate'} != {'status': 'skipped', 'reason': 'duplicate'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_a_review_sent_again_is_stored_once_and_enriched_once
========================= 1 failed, 1 warning in 0.74s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py .       [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py .       [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py .       [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

## Reasons

- **Tests the item.** A review sent again is stored once and enriched once.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a review the duplicate check found is answered as a success, as if it were stored and enriched again, not as a skipped duplicate), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 1, a re-read review is a duplicate; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 1, a re-read review is a duplicate; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
