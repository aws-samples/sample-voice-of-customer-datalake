---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_arm_old_runs_the_skills_of_the_bundle_git_holds_and_names_it_in_every_session
digest: 555c4e14e4f11b4c6308cd94c5cc3c08fed3e331f7c18e78264b2f624fdffaaa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_arm_old_runs_the_skills_of_the_bundle_git_holds_and_names_it_in_every_session
```



## Break

An answered send is settled at its worst case, not its usage.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -689,7 +689,7 @@
         for send in resent:
             self._settle(send, Decimal(0) if send in call.throttled else call.bound, {**entry, 'resent': True})
         usd, tokens = self._answered(answer, request, model, call.bound)
-        self._settle(last, usd, entry | tokens)
+        self._settle(last, call.bound, entry | tokens)  # voc-eval break
         self._count(call)
         if self.ledger.refused:   # (the meter stopped on this answer or its ledger: the meter's, never the arm's)
             self.capped = True
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:384: in test_arm_old_runs_the_skills_of_the_bundle_git_holds_and_names_it_in_every_session
E   assert (b'{"schema":...36973100000')) == (b'{"schema":...02000000000'))
E     
E     At index 1 diff: Decimal('0.036973100000') != Decimal('0.002000000000')
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_arm_old_runs_the_skills_of_the_bundle_git_holds_and_names_it_in_every_session
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

## Reasons

- **Tests the item.** Arm old runs the skills of the bundle git holds and names it in every session.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an answered send is settled at its worst case, not its usage), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
