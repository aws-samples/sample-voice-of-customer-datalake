---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_publication_date_off_its_shape_reads_nothing[none]
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_publication_date_off_its_shape_reads_nothing[none]'
```



## Break

`or` made `and` (line 286).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -283,7 +283,7 @@
 def _instant(stamp: object) -> datetime | None:
     """A ``PUBLISHED`` stamp as a time (compared as times: ``...14.5Z`` is after ``...14Z``, as text it is not); None
     for anything else, a stamp of that form that is no real time (``2026-13-45T25:61:61Z``) too."""
-    if not isinstance(stamp, str) or not PUBLISHED.match(stamp):
+    if not isinstance(stamp, str) and not PUBLISHED.match(stamp):
         return None
     try:
         return datetime.fromisoformat(stamp.replace('Z', '+00:00'))
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:570: in test_a_publication_date_off_its_shape_reads_nothing
E   assert False
E    +  where False = isinstance(TypeError("expected string or bytes-like object, got 'NoneType'"), <class 'custom_resources.fable_price.fable_price.ReadFailed'>)
E    +    where <class 'custom_resources.fable_price.fable_price.ReadFailed'> = resource.ReadFailed
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_publication_date_off_its_shape_reads_nothing[none]
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** A publication date off its shape reads nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 286)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
