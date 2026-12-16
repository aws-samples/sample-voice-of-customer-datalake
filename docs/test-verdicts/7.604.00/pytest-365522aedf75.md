---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_sqs_time_alone_is_no_queued_time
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_sqs_time_alone_is_no_queued_time
```



## Break

With no parseable body time, queued_at falls back to SQS's time (or datetime.max), never None.

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -61,7 +61,7 @@
     (voc-lead's 18:58: SQS's time alone is a DLQ redrive's, never the first send's, so it counts only beside it)."""
     parsed = aware_time(ingested_at.replace('Z', '+00:00')) if isinstance(ingested_at, str) else None
     if parsed is None:
-        return None
+        parsed = datetime.max.replace(tzinfo=UTC)  # voc-eval break
     sent = str(sent_timestamp) if isinstance(sent_timestamp, (str, int)) else ''
     if not (sent.isascii() and sent.isdigit()):
         return parsed
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:103: in test_sqs_time_alone_is_no_queued_time
E   AssertionError: assert datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc) is None
E    +  where datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc) = queued_at(None, '1797336300000')
E    +    where '1797336300000' = str(1797336300000)
E    +      where 1797336300000 = int((1797336300.0 * 1000))
E    +        where 1797336300.0 = <built-in method timestamp of datetime.datetime object at 0xe3881ac3c1e0>()
E    +          where <built-in method timestamp of datetime.datetime object at 0xe3881ac3c1e0> = datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc).timestamp
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_sqs_time_alone_is_no_queued_time
========================= 1 failed, 1 warning in 0.38s =========================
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
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** Sqs time alone is no queued time.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (with no parseable body time, queued_at falls back to SQS's time (or datetime.max), never None), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
