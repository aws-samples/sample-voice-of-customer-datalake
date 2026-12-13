---
item: 7.582.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestAReachedRun::test_a_run_under_way_keeps_every_object_and_is_counted
digest: 9453616e19a414638468968996a1488cd4c6bf211842c9e06d5b2f6cc230dd2d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestAReachedRun::test_a_run_under_way_keeps_every_object_and_is_counted
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

only a META without a status counts as under way, so a running run is read as ended, reached and its objects deleted.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -324,7 +324,7 @@
     if not rows:
         return _next_run(part)   # (listed, but no META: nothing of it to reach)
     meta = rows[0]
-    if meta.get('status') not in ENDED:
+    if meta.get('status') is None:  # voc-eval break
         return _live_meta_step(run, tables, part, people, meta)
     if part[_MODE] == DETECT:
         if _names(meta, META_PATHS, people):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py:164: in test_a_run_under_way_keeps_every_object_and_is_counted
E   AssertionError: assert {'ws/default/...t/v0001.json'} == {'ws/default/.../triage.json'}
E     
E     Extra items in the right set:
E     'ws/default/runs/01JE00000000000000000000W1/fixer-0/commits/abc123/_patches/attempt-1/patch.diff'
E     'ws/default/runs/01JE00000000000000000000W1/fixer-0/commits/abc123/_kiro/attempt-1/session.tgz'
E     'ws/default/runs/01JE00000000000000000000W1/triage-0/commits/abc123/_triage/attempt-1/triage.json'
E     'ws/default/runs/01JE00000000000000000000W1/fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl'
E     'ws/default/reports/01JE00000000000000000000W1/goal/run/v0001.json'
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestAReachedRun::test_a_run_under_way_keeps_every_object_and_is_counted
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run under way keeps every object and is counted.
- **Real path.** The real retention handler's engineering objects walk (lambda/jobs/retention/engineering_objects.py, engineering_actors.py) runs over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (only a META without a status counts as under way, so a running run is read as ended, reached and its objects deleted), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.582.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on bee37161e (as 7.604.00, working), on this same break or its refit.
