---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_read_timeout_after_a_resend_is_the_arms_and_each_send_counts_at_its_worst_case
digest: 0b58994f847bf304541b8c486ffbc3a8e1d2ce7a412f4c68866ba18d1351aa5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_read_timeout_after_a_resend_is_the_arms_and_each_send_counts_at_its_worst_case
```



## Break

A model timeout stops the command as the meter's.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -667,7 +667,7 @@
         except BaseException as error:
             if isinstance(error, CapReached) or self.ledger.refused:
                 self.capped = True   # (a cap, or the ledger failing to write: the meter's, never the arm's)
-            elif isinstance(error, ModelTimedOut):
+            elif False:  # voc-eval break
                 pass   # (the model gave no answer in the harness's read timeout: the arm's own slowness, its session
                 # failed by the runner, as in a run; the command goes on)
             else:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:286: in test_a_read_timeout_after_a_resend_is_the_arms_and_each_send_counts_at_its_worst_case
E   AssertionError: assert ('ModelTimedO...80424000000')) == ('ModelTimedO...80424000000'))
E     
E     At index 1 diff: 'ModelTimedOut' != ''
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_read_timeout_after_a_resend_is_the_arms_and_each_send_counts_at_its_worst_case
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** A read timeout after a resend is the arms and each send counts at its worst case.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a model timeout stops the command as the meter's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
