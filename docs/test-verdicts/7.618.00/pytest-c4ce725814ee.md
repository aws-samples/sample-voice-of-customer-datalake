---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_a_list_holding_anything_but_strings_is_refused[value0]
digest: 9f512e28ffdea9fd9e2a8a91c8d7efac7c1bba2a476ba5bde83ec2423c1122d0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_a_list_holding_anything_but_strings_is_refused[value0]'
```



## Break

'{field} must be a list of stri' made 'voc-eval' (line 298).

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -295,7 +295,7 @@
     if not isinstance(value, list):
         raise ValidationError(f'{field} must be a list of strings, got {type(value).__name__}')
     if not all(isinstance(entry, str) for entry in value):
-        raise ValidationError(f'{field} must be a list of strings')
+        raise ValidationError(f'voc-eval')
     return list(value)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py F                   [100%]
voc-datalake/lambda/shared/test/test_api_mutation.py:193: in test_a_list_holding_anything_but_strings_is_refused
E   AssertionError: assert 'voc-eval' == 'sentiments m...st of strings'
E     
E     - sentiments must be a list of strings
E     + voc-eval
FAILED voc-datalake/lambda/shared/test/test_api_mutation.py::TestValidateStringList::test_a_list_holding_anything_but_strings_is_refused[value0]
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_mutation.py .                   [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** A list holding anything but strings is refused.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{field} must be a list of stri' made 'voc-eval' (line 298)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
