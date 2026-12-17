---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_a_message_queued_before_the_removal_is_refused_whatever_removed_it[request]
digest: c5652a6753498d66e9ab735a8931ae406ca8d3d3fe38bc0a2c7bc414d45b2846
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_erased_items.py::test_a_message_queued_before_the_removal_is_refused_whatever_removed_it[request]'
```



## Break

A refusal before the removal drops the tombstone's kind (always None).

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -132,7 +132,7 @@
     if queued is None or deleted is None or queued < deleted:
         # queued before the removal (or a time unknown): refused whatever removed it, its job never read
         own = tombstone.get('kind')
-        return Judgement(tombstone=True, refused=Refusal(str(own) if own in KINDS else None, at))
+        return Judgement(tombstone=True, refused=Refusal(None, at))  # voc-eval break
     kind = _kind(tombstone, read)
     return Judgement(tombstone=True, refused=Refusal(kind, at) if kind in (None, KIND_REQUEST) else None)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:49: in test_a_message_queued_before_the_removal_is_refused_whatever_removed_it
E   AssertionError: assert Refusal(kind=...:00:00+00:00') == Refusal(kind=...:00:00+00:00')
E     
E     Omitting 1 identical items, use -vv to show
E     Differing attributes:
E     ['kind']
E     
E     Drill down into differing attribute kind:
E       kind: None != 'request'
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_a_message_queued_before_the_removal_is_refused_whatever_removed_it[request]
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

## Reasons

- **Tests the item.** A message queued before the removal is refused whatever removed it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a refusal before the removal drops the tombstone's kind (always None)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
