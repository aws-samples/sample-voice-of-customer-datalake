---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_an_erasure_tombstone_with_neither_kind_nor_job_refuses_after_it_too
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_an_erasure_tombstone_with_neither_kind_nor_job_refuses_after_it_too
```



## Break

A tombstone with no kind and no job that is not a window's is taken as a whole-source erase.

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -105,7 +105,7 @@
         return str(kind)
     job_id = tombstone.get('job_id')
     if not isinstance(job_id, str) or not job_id:
-        return KIND_RETENTION if tombstone.get('mode') == MODE_RETENTION else None
+        return KIND_RETENTION if tombstone.get('mode') == MODE_RETENTION else KIND_SOURCE  # voc-eval break
     ws = tombstone.get('workspace_id')
     # a workspace's job partition (ws_repo ``erasure_job_pk``'s key; a scope is built only in the layer)
     partitions = [ERASURE_JOB_PK, *([f'WS#{ws}#{ERASURE_JOB_PK}'] if isinstance(ws, str) and ws else [])]
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:116: in test_an_erasure_tombstone_with_neither_kind_nor_job_refuses_after_it_too
E   AssertionError: assert None == Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00')
E    +  where None = refusal(<shared.test.test_erased_items.Rows object at 0xf86bdf079fd0>, 'web', 'f1', None, datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc))
E    +    where <shared.test.test_erased_items.Rows object at 0xf86bdf079fd0> = Rows({'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase', 'deleted_at': '2026-12-15T12:00:00+00:00'})
E    +      where {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase', 'deleted_at': '2026-12-15T12:00:00+00:00'} = _tombstone()
E    +  and   Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') = Refusal(None, '2026-12-15T12:00:00+00:00')
E    +    where '2026-12-15T12:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xf86be0be7510>()
E    +      where <built-in method isoformat of datetime.datetime object at 0xf86be0be7510> = datetime.datetime(2026, 12, 15, 12, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_an_erasure_tombstone_with_neither_kind_nor_job_refuses_after_it_too
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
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

- **Tests the item.** An erasure tombstone with neither kind nor job refuses after it too.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a tombstone with no kind and no job that is not a window's is taken as a whole-source erase), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
