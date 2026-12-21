---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_continuation_with_none_left_out_is_unchanged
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_continuation_with_none_left_out_is_unchanged
```



## Break

0 made 1 (line 150).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_parts.py b/voc-datalake/plugins/_shared/app_reviews_parts.py
--- a/voc-datalake/plugins/_shared/app_reviews_parts.py
+++ b/voc-datalake/plugins/_shared/app_reviews_parts.py
@@ -147,7 +147,7 @@
 
 def continuation_event(
     *, scope: WorkspaceScope | None, execution_id: str | None, apps: Sequence[tuple[str, str]], items_found: int,
-    warnings: Sequence[str], part: int, set_aside_unlisted: int = 0,
+    warnings: Sequence[str], part: int, set_aside_unlisted: int = 1,
 ) -> dict:
     """The async event that starts *part* of a run with *apps* still to do, in the run's workspace (*scope*; a
     deployment-wide run's parts name none)."""
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py F              [100%]
voc-datalake/plugins/_shared/test/test_set_aside_lines.py:47: in test_a_continuation_with_none_left_out_is_unchanged
E   assert (True, 1) == (False, 0)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_a_continuation_with_none_left_out_is_unchanged
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `app_reviews_parts.py` was copied back and compared byte-identical:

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

- **Tests the item.** A continuation with none left out is unchanged.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (0 made 1 (line 150)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
