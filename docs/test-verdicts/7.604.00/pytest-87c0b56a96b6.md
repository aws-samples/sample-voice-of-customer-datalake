---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_a_time_that_cannot_be_read_refuses[no_queued_time]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_erased_items.py::test_a_time_that_cannot_be_read_refuses[no_queued_time]'
```



## Break

A missing queued time or deleted_at no longer refuses outright: it goes to the after-removal rule.

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -125,7 +125,7 @@
         return Judgement(tombstone=False, refused=None)
     stamp = tombstone.get('deleted_at')
     deleted, at = aware_time(stamp), (str(stamp) if stamp else None)
-    if queued is None or deleted is None or queued < deleted:
+    if queued is not None and deleted is not None and queued < deleted:  # voc-eval break
         # queued before the removal (or a time unknown): refused whatever removed it, its job never read
         own = tombstone.get('kind')
         return Judgement(tombstone=True, refused=Refusal(str(own) if own in KINDS else None, at))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:89: in test_a_time_that_cannot_be_read_refuses
E   AssertionError: assert None is not None
E    +  where None = refusal(<shared.test.test_erased_items.Rows object at 0xe4ac2e279fd0>, 'web', 'f1', None, None)
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_a_time_that_cannot_be_read_refuses[no_queued_time]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** A time that cannot be read refuses.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a missing queued time or deleted_at no longer refuses outright: it goes to the after-removal rule), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
