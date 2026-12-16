---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_erasure_tombstone_whose_job_cannot_be_read_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_erasure_tombstone_whose_job_cannot_be_read_is_refused
```



## Break

An erasure whose job row cannot be read is taken as a whole-source erase (fails open).

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -113,7 +113,7 @@
         job = read({'pk': partition, 'sk': job_id}, JOB_ATTRIBUTES)
         if job is not None:
             return tombstone_kind(tombstone.get('mode'), job.get('field'))
-    return None
+    return KIND_SOURCE  # voc-eval break
 
 
 def judgement(read: Read, source: str, feedback_id: str, ws: str | None, queued: datetime | None) -> Judgement:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:78: in test_an_old_erasure_tombstone_whose_job_cannot_be_read_is_refused
E   AssertionError: assert None == Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00')
E    +  where None = refusal(<shared.test.test_erased_items.Rows object at 0xe7caeb2ddfd0>, 'web', 'f1', None, datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc))
E    +  and   Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') = Refusal(None, '2026-12-15T12:00:00+00:00')
E    +    where '2026-12-15T12:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xe7caec65ba20>()
E    +      where <built-in method isoformat of datetime.datetime object at 0xe7caec65ba20> = datetime.datetime(2026, 12, 15, 12, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_erasure_tombstone_whose_job_cannot_be_read_is_refused
========================= 1 failed, 1 warning in 0.37s =========================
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
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

- **Tests the item.** An old erasure tombstone whose job cannot be read is refused.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an erasure whose job row cannot be read is taken as a whole-source erase (fails open)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
