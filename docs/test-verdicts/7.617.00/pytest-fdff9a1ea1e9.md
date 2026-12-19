---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_the_kept_prices_are_read_only
digest: ac6a44b291c09578cc02e955dd15924c794f15ab5f9a26a8afd88c975a8f0c8f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_the_kept_prices_are_read_only
```



## Break

`==` made `!=` (line 277).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -274,7 +274,7 @@
     missing or of another type, a status not one of ``PRICE_READ_STATUSES``, ``lasting`` there and not a boolean, a
     model id or part off its shape, a model's prices without input and output, a figure off ``_price_part``'s rules
     or at 0) raises ``ValueError``, never half read: the shape the resource writes and keeps (its ``_kept``)."""
-    if raw is None or raw.strip() == '':
+    if raw is None or raw.strip() != '':
         return None
     try:
         given = json.loads(raw)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py:170: in test_the_kept_prices_are_read_only
E   assert None is not None
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py::test_the_kept_prices_are_read_only
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `caps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_price_read.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** The kept prices are read only.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`==` made `!=` (line 277)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
