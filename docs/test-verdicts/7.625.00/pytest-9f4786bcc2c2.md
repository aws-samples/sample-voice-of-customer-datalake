---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
```



## Break

Returns None (line 18).

```diff
diff --git a/voc-datalake/plugins/_shared/set_aside_lines.py b/voc-datalake/plugins/_shared/set_aside_lines.py
--- a/voc-datalake/plugins/_shared/set_aside_lines.py
+++ b/voc-datalake/plugins/_shared/set_aside_lines.py
@@ -15,7 +15,7 @@
 
 def is_set_aside_line(line: str) -> bool:
     """Whether *line* is the base's line of an item set aside or dropped."""
-    return _SET_ASIDE_LINE.search(line) is not None
+    return None  # voc-eval break
 
 
 def set_aside_left_out(lines: Sequence[str]) -> int:
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py F              [100%]
voc-datalake/plugins/_shared/test/test_set_aside_lines.py:41: in test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
E   assert (21, "and 2 m...e run's log)") == (21, "and 7 m...e run's log)")
E     
E     At index 1 diff: "and 2 more set aside (in the run's log)" != "and 7 more set aside (in the run's log)"
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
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

- **Tests the item.** A completed rows set aside lines past the cap are counted.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (1 made 2 (line 36)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
- Recorded again by voc-eval/248 at 70aceb5cd for 7.626.00 (the cap nit moved this test's file, and its verdict's break no longer places: a mutant of the moved lines).
