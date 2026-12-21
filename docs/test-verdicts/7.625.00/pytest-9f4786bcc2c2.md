---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
digest: b7dbc70ce79ffd806b2f88538eef773ae98a2e59ac477639caad582525018f39
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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

1 made 2 (line 36).

```diff
diff --git a/voc-datalake/plugins/_shared/set_aside_lines.py b/voc-datalake/plugins/_shared/set_aside_lines.py
--- a/voc-datalake/plugins/_shared/set_aside_lines.py
+++ b/voc-datalake/plugins/_shared/set_aside_lines.py
@@ -33,7 +33,7 @@
     cut here), the last line kept says how many (``more_set_aside``); otherwise the first *cap*, as before."""
     if len(lines) <= cap and not unlisted:
         return list(lines)
-    left_out = unlisted + set_aside_left_out(lines[cap - 1:])
+    left_out = unlisted + set_aside_left_out(lines[cap - 2:])
     if not left_out:
         return list(lines[:cap])
     return [*lines[:cap - 1], more_set_aside(left_out)]
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py F              [100%]
voc-datalake/plugins/_shared/test/test_set_aside_lines.py:37: in test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
E   assert (20, "and 9 m...e run's log)") == (20, "and 8 m...e run's log)")
E     
E     At index 1 diff: "and 9 more set aside (in the run's log)" != "and 8 more set aside (in the run's log)"
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_completed_rows_set_aside_lines_past_the_cap_are_counted
========================= 1 failed, 1 warning in 0.12s =========================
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
