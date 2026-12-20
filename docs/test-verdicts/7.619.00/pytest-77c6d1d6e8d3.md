---
item: 7.619.00
test: voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_one_entry_past_the_count_cap_is_refused_before_any_entry_is_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_one_entry_past_the_count_cap_is_refused_before_any_entry_is_read
```



## Break

'{field} must hold at most {MAX' made 'voc-eval' (line 308).

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -305,7 +305,7 @@
     if not isinstance(value, list):
         raise ValidationError(f'{field} must be a list of strings, got {type(value).__name__}')
     if len(value) > MAX_SELECTION_ENTRIES:
-        raise ValidationError(f'{field} must hold at most {MAX_SELECTION_ENTRIES} entries')
+        raise ValidationError(f'voc-eval')
     if not all(isinstance(entry, str) for entry in value):
         raise ValidationError(f'{field} must be a list of strings')
     if any(len(entry) > MAX_SELECTION_ENTRY_CHARS for entry in value):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py F                   [100%]
voc-datalake/lambda/shared/test/test_api_mutation.py:212: in test_one_entry_past_the_count_cap_is_refused_before_any_entry_is_read
E   AssertionError: assert 'voc-eval' == 'categories m...t 100 entries'
E     
E     - categories must hold at most 100 entries
E     + voc-eval
FAILED voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_one_entry_past_the_count_cap_is_refused_before_any_entry_is_read
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

## Reasons

- **Tests the item.** One entry past the count cap is refused before any entry is read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{field} must hold at most {MAX' made 'voc-eval' (line 308)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00-2 (at a4c747b4d, tree 84111087): train 7.619.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
