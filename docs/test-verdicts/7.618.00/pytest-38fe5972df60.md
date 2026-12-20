---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_without_a_state_machine_the_fallback_is_given_the_checked_lists
digest: e6d86d540391d5a73a6ef5bbec73daf60db1a52c5cbd1558cf307f474a3f2e8a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_without_a_state_machine_the_fallback_is_given_the_checked_lists
```



## Break

Returns None (line 299).

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -310,7 +310,7 @@
         raise ValidationError(f'{field} must be a list of strings')
     if any(len(entry) > MAX_SELECTION_ENTRY_CHARS for entry in value):
         raise ValidationError(f'{field} entries must be at most {MAX_SELECTION_ENTRY_CHARS} characters')
-    return list(value)
+    return None  # voc-eval break
 
 
 def get_caller_groups(event: dict) -> list[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py F  [100%]
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py:375: in test_without_a_state_machine_the_fallback_is_given_the_checked_lists
E   AssertionError: assert ([], None, []) == ([], ['app'], [])
E     
E     At index 1 diff: None != ['app']
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheResearchJob::test_without_a_state_machine_the_fallback_is_given_the_checked_lists
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **Tests the item.** Without a state machine the fallback is given the checked lists.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 299)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
