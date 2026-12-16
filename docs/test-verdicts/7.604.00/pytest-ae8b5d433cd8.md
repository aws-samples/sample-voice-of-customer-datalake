---
item: 7.604.00
test: voc-datalake/lambda/jobs/retention/test/test_source_erasure.py::test_a_whole_source_erases_tombstones_say_so
digest: ebeec77d71de48cd75e96c0e176a4c29a1ac3c24fc3e535a68fa4a473d80c8cb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_source_erasure.py::test_a_whole_source_erases_tombstones_say_so
```



## Break

Voc-retention writes a tombstone's kind without the run's field (the run's field dropped before the tombstone is made).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -98,6 +98,7 @@
     (``DEIDENTIFY_TIME_FIELDS``: the attempt's ``started_at``, the outcome's ``deidentified_at``); a deletion's (no
     action: a deleted item's tombstone; or any other, a ballots erasure's ``erasing`` / ``erased``) ``deleted_at``."""
     time_field = DEIDENTIFY_TIME_FIELDS.get(action or '', 'deleted_at')
+    run = {**run, 'field': None}  # voc-eval break
     return {
         **tombstone_key(source, item_id, scope), 'source': source, 'store': store,
         'mode': run['mode'], 'run_id': run['run_id'], 'legal_basis': legal_basis_for(run, source),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_source_erasure.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_source_erasure.py:359: in test_a_whole_source_erases_tombstones_say_so
E   AssertionError: assert [('own', 'erase', 'request')] == [('own', 'erase', 'source')]
E     
E     At index 0 diff: ('own', 'erase', 'request') != ('own', 'erase', 'source')
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_source_erasure.py::test_a_whole_source_erases_tombstones_say_so
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_source_erasure.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_source_erasure.py .         [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_source_erasure.py .         [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** A whole source erases tombstones say so.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (voc-retention writes a tombstone's kind without the run's field (the run's field dropped before the tombstone is made)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
