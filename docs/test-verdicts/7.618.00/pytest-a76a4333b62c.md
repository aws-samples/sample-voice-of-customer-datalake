---
item: 7.618.00
test: voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepInitializeChecksTheSelection::test_a_null_selection_reads_all
digest: 0fcb3a401602877c361318c60ffc08a43321f527ece4a57660ca22b5bf55a022
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0923098b3
tree: 85788b6af8da44e424d1cb9af43b37374cc0fc96
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepInitializeChecksTheSelection::test_a_null_selection_reads_all
```



## Break

Returns None (line 294).

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -291,7 +291,7 @@
         ValidationError: for a value that is no list, or a list holding anything but strings.
     """
     if value is None:
-        return []
+        return None  # voc-eval break
     if not isinstance(value, list):
         raise ValidationError(f'{field} must be a list of strings, got {type(value).__name__}')
     if not all(isinstance(entry, str) for entry in value):
```

## Red

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py F [100%]
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py:493: in test_a_null_selection_reads_all
E   assert (None, None, None) == ([], [], [])
E     
E     At index 0 diff: None != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/research/test/test_research_step_handler_mutation.py::TestStepInitializeChecksTheSelection::test_a_null_selection_reads_all
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/research/test/test_research_step_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

## Reasons

- **Tests the item.** A null selection reads all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 294)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00-2 (at 0923098b3, tree 85788b6a): train 7.618.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
