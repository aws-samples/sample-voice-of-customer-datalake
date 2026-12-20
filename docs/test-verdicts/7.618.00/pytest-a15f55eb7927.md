---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_absent_or_null_is_an_empty_list
digest: 3fc32cf845bffef645304644bcc7ae483b368ab8ba8ebd3b391756db8d2de8cc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: a4c747b4d
tree: 8411108793cc568efc9a126b3a6130e0ff5d6ec7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_absent_or_null_is_an_empty_list
```



## Break

Returns None (line 294).

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -301,7 +301,7 @@
         ValidationError: for a value that is no list, a list holding anything but strings, or a list past a cap.
     """
     if value is None:
-        return []
+        return None  # voc-eval break
     if not isinstance(value, list):
         raise ValidationError(f'{field} must be a list of strings, got {type(value).__name__}')
     if len(value) > MAX_SELECTION_ENTRIES:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py F                   [100%]
voc-datalake/lambda/shared/test/test_api_mutation.py:180: in test_absent_or_null_is_an_empty_list
E   AssertionError: assert None == []
E    +  where None = validate_string_list(None, 'sources')
FAILED voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_absent_or_null_is_an_empty_list
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **Tests the item.** Absent or null is an empty list.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 294)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00-2 (at a4c747b4d, tree 84111087): train 7.619.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
