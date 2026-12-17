---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_past_its_hand_over_cap_fails_named
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_past_its_hand_over_cap_fails_named
```



## Break

The cap's error gains a full stop.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -479,5 +479,5 @@
         run['erasure_id'] = job['erasure_id']   # the secret's row, spent as it was taken (runs.py ``erasure_of``)
     if run['generation'] >= MAX_GENERATIONS:
         registries.emit(registries.FAILED_METRIC, 'TooManyHandOvers')
-        return _finish(aggregates, run, STATUS_FAILED, 'Stopped after too many hand-overs')
+        return _finish(aggregates, run, STATUS_FAILED, 'Stopped after too many hand-overs.')  # voc-eval break
     return _walked(aggregates, workspaces, s3, bucket, run, job, time_left, hand_over)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:387: in test_a_run_past_its_hand_over_cap_fails_named
E   AssertionError: assert 'Stopped afte...y hand-overs.' == 'Stopped afte...ny hand-overs'
E     
E     - Stopped after too many hand-overs
E     + Stopped after too many hand-overs.
E     ?                                  +
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_past_its_hand_over_cap_fails_named
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** A run past its hand over cap fails named.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the cap's error gains a full stop), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
