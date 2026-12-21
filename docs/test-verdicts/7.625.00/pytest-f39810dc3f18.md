---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestListed::test_other_lines_past_the_cap_are_left_out_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestListed::test_other_lines_past_the_cap_are_left_out_as_before
```



## Break

Returns None (line 38).

```diff
diff --git a/voc-datalake/plugins/_shared/set_aside_lines.py b/voc-datalake/plugins/_shared/set_aside_lines.py
--- a/voc-datalake/plugins/_shared/set_aside_lines.py
+++ b/voc-datalake/plugins/_shared/set_aside_lines.py
@@ -35,5 +35,5 @@
         return list(lines)
     left_out = unlisted + set_aside_left_out(lines[cap - 1:])
     if not left_out:
-        return list(lines[:cap])
+        return None  # voc-eval break
     return [*lines[:cap - 1], more_set_aside(left_out)]
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py F              [100%]
voc-datalake/plugins/_shared/test/test_set_aside_lines.py:24: in test_other_lines_past_the_cap_are_left_out_as_before
E   AssertionError: assert None == ['a', 'b', 'c']
E    +  where None = listed(['a', 'b', 'c', 'd'], 3)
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
