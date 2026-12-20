---
item: 7.619.00
test: voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_one_entry_past_the_count_cap_is_refused_before_any_entry_is_read
digest: 0e07eab571f2508a5652b20bd5d870a59d9acb78ce908214b52ea98b210f7744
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
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

## Reasons

- **Tests the item.** One entry past the count cap is refused before any entry is read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{field} must hold at most {MAX' made 'voc-eval' (line 308)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
