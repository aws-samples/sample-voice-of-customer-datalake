---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_cache_field_that_is_any_count_or_none_stops_the_command[text]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_cache_field_that_is_any_count_or_none_stops_the_command[text]'
```



## Break

An answer reporting cache tokens is counted at its usage, not its worst case.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -717,7 +717,7 @@
         if any(not is_count(cache) or cache for cache in caches):
             self.ledger.stop(f'an answer reported cache tokens ({caches}), which the meter does not price: counted at '
                              'its worst case, and the command stops')
-            usd = max(usd, bound)
+            pass  # voc-eval break
         if tokens_in > _size(request) + INPUT_MARGIN_TOKENS or tokens_out > (_output_cap(request) or 0):
             self.ledger.stop(f'an answer used {tokens_in} in and {tokens_out} out, past its worst case: the bound '
                              'failed, and the command stops')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:749: in test_a_cache_field_that_is_any_count_or_none_stops_the_command
E   AssertionError: assert (True, [Decim...0012000000')]) == (True, [Decim...0212000000')])
E     
E     At index 1 diff: [Decimal('0.000012000000')] != [Decimal('0.340212000000')]
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_cache_field_that_is_any_count_or_none_stops_the_command[text]
========================= 1 failed, 1 warning in 0.35s =========================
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

- **Tests the item.** A cache field that is any count or none stops the command.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an answer reporting cache tokens is counted at its usage, not its worst case), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
