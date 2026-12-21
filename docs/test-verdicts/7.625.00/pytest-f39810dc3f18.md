---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestListed::test_other_lines_past_the_cap_are_left_out_as_before
digest: 5c3ac8f55cf3f148f3ad97edea646b22815d1acaf12d62d981f2c7475b22ae6d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestListed::test_other_lines_past_the_cap_are_left_out_as_before
```



## Break

`is not None` made `is None` (line 18).

```diff
diff --git a/voc-datalake/plugins/_shared/set_aside_lines.py b/voc-datalake/plugins/_shared/set_aside_lines.py
--- a/voc-datalake/plugins/_shared/set_aside_lines.py
+++ b/voc-datalake/plugins/_shared/set_aside_lines.py
@@ -15,7 +15,7 @@
 
 def is_set_aside_line(line: str) -> bool:
     """Whether *line* is the base's line of an item set aside or dropped."""
-    return _SET_ASIDE_LINE.search(line) is not None
+    return _SET_ASIDE_LINE.search(line) is None
 
 
 def set_aside_left_out(lines: Sequence[str]) -> int:
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py F              [100%]
voc-datalake/plugins/_shared/test/test_set_aside_lines.py:24: in test_other_lines_past_the_cap_are_left_out_as_before
E   assert ['a', 'b', 'c...e run's log)"] == ['a', 'b', 'c']
E     
E     Left contains one more item: "and 1 more set aside (in the run's log)"
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestListed::test_other_lines_past_the_cap_are_left_out_as_before
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `set_aside_lines.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** Other lines past the cap are left out as before.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 38)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
- Recorded again by voc-eval/248 at 70aceb5cd for 7.626.00 (the cap nit moved this test's file, and its verdict's break no longer places: a mutant of the moved lines).
