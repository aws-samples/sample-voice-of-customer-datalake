---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_refused_put_records_the_mode_found_and_its_code_and_never_fails[AccessDeniedException-inherit-Create]
digest: 48cdd9fb1dcc6af5405d248d74e5063fa8c86d89549f853f88134bafbc4315bf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_refused_put_records_the_mode_found_and_its_code_and_never_fails[AccessDeniedException-inherit-Create]'
```



## Break

A refused put is taken as an unknown outcome whatever its code.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -477,7 +477,7 @@
     except _OutOfTime as late:
         raise _PutNotTried(late.left) from late
     except AwsRefused as refused:
-        if refused.code not in NO_EFFECT_CODES:
+        if True:  # voc-eval break
             raise _PutUnknown(f'the put: {refused.code}') from refused
         logger.warning('Not set: the put was refused, so the mode found (%r) is recorded and Fable stays refused: %s',
                        found, refused)
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:581: in test_a_refused_put_records_the_mode_found_and_its_code_and_never_fails
E   AssertionError: assert {'mode': 'unk...: 'NOT_TRIED'} == {'mode': 'inh...T_TRIED', ...}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'put': 'unknown'} != {'put': 'false'}
E     {'mode': 'unknown'} != {'mode': 'inherit'}
E     Right contains 1 more item:
E     {'putRefused': 'AccessDeniedException'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_refused_put_records_the_mode_found_and_its_code_and_never_fails[AccessDeniedException-inherit-Create]
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `fable_retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

## Reasons

- **Tests the item.** A refused put records the mode found and its code and never fails.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a refused put is taken as an unknown outcome whatever its code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
