---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_the_judgement_says_whether_a_removal_left_a_tombstone
digest: dfdff8b49912479d0755c88c5daf2186c4e0adf94d2d7ff870bce05900da09ba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_the_judgement_says_whether_a_removal_left_a_tombstone
```



## Break

With no tombstone the judgement refuses anyway (Refusal(None, None)).

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -122,7 +122,7 @@
     written)."""
     tombstone = read(tombstone_key(source, feedback_id, ws), TOMBSTONE_ATTRIBUTES)
     if tombstone is None:
-        return Judgement(tombstone=False, refused=None)
+        return Judgement(tombstone=False, refused=Refusal(None, None))  # voc-eval break
     stamp = tombstone.get('deleted_at')
     deleted, at = aware_time(stamp), (str(stamp) if stamp else None)
     if queued is None or deleted is None or queued < deleted:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:146: in test_the_judgement_says_whether_a_removal_left_a_tombstone
E   AssertionError: assert Judgement(tom...eted_at=None)) == Judgement(tom... refused=None)
E     
E     Omitting 1 identical items, use -vv to show
E     Differing attributes:
E     ['refused']
E     
E     Drill down into differing attribute refused:
E       refused: Refusal(kind=None, deleted_at=None) != None
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_the_judgement_says_whether_a_removal_left_a_tombstone
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.38s =========================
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

- **Tests the item.** The judgement says whether a removal left a tombstone.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (with no tombstone the judgement refuses anyway (Refusal(None, None))), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
