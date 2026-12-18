---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_call_whose_worst_case_passes_the_cap_is_never_sent_and_its_session_is_capped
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_call_whose_worst_case_passes_the_cap_is_never_sent_and_its_session_is_capped
```



## Break

Reserve() never checks the command's own cap.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -473,7 +473,7 @@
         command stopped (every later send too)."""
         if bound is None:
             self.stop('a call to a model with no price or no output cap, never sent: the ledger could not bound it')
-        elif (mine := self.spent + sum(self.outstanding.values(), Decimal(0))) + bound > self.cap_usd:
+        elif (mine := self.spent + sum(self.outstanding.values(), Decimal(0))) + bound > self.cap_usd and False:  # voc-eval break
             self.stop(f"this command's cap: ${mine:.2f} spent or reserved of ${self.cap_usd:.2f}, the next send may "
                       f'cost ${bound:.2f}')
         elif self.total + bound > self.total_cap_usd:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:238: in test_a_call_whose_worst_case_passes_the_cap_is_never_sent_and_its_session_is_capped
E   assert (0, 8, 8) == (4, 2, 2)
E     
E     At index 0 diff: 0 != 4
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_call_whose_worst_case_passes_the_cap_is_never_sent_and_its_session_is_capped
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

## Reasons

- **Tests the item.** A call whose worst case passes the cap is never sent and its session is capped.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (reserve() never checks the command's own cap), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
