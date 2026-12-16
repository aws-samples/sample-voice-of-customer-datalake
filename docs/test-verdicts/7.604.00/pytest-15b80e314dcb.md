---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_queued_stamp.py::test_a_message_without_its_queued_time_is_stamped_now
digest: c8c2522d588ec1fef9825f6764876f065a6f840ba828d22ccbd81475037de790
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_queued_stamp.py::test_a_message_without_its_queued_time_is_stamped_now
```



## Break

Stamped ignores the now it is given.

```diff
diff --git a/voc-datalake/lambda/shared/queued_stamp.py b/voc-datalake/lambda/shared/queued_stamp.py
--- a/voc-datalake/lambda/shared/queued_stamp.py
+++ b/voc-datalake/lambda/shared/queued_stamp.py
@@ -20,4 +20,4 @@
 
 def stamped(message: Mapping[str, Any], now: str | None = None) -> dict[str, Any]:
     """``message`` with its ``ingested_at`` now (UTC, ISO with its offset), over any it carries."""
-    return {**message, INGESTED_AT: now or now_iso()}
+    return {**message, INGESTED_AT: now_iso()}  # voc-eval break
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_stamp.py F                   [100%]
voc-datalake/lambda/shared/test/test_queued_stamp.py:9: in test_a_message_without_its_queued_time_is_stamped_now
E   AssertionError: assert {'id': 'r1', ...260431+00:00'} == {'id': 'r1', ...:00:00+00:00'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'ingested_at': '2026-12-16T12:00:00.260431+00:00'} != {'ingested_at': '2026-12-15T12:00:00+00:00'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_queued_stamp.py::test_a_message_without_its_queued_time_is_stamped_now
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `queued_stamp.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_stamp.py .                   [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_stamp.py .                   [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_stamp.py .                   [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

## Reasons

- **Tests the item.** A message without its queued time is stamped now.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (stamped ignores the now it is given), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
