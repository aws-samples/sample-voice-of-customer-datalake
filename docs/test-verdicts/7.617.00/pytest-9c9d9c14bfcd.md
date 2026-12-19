---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_blank_region_is_refused_where_the_functions_own_is_blank_too
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_blank_region_is_refused_where_the_functions_own_is_blank_too
```



## Break

`or` made `and` (line 438).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -435,7 +435,7 @@
     region, partition, model_id, parameter = (str(properties.get(name, ''))
                                               for name in ('region', 'partition', 'model', 'recordParameter'))
     refused = [said for off, said in (
-        (not region or region != own, f'region {region!r} is not this function\'s own ({own!r})'),
+        (not region and region != own, f'region {region!r} is not this function\'s own ({own!r})'),
         (not partition, 'partition is the stack\'s partition, never blank'),
         (model_id not in READS, f'model is one of {sorted(READS)}, never {model_id!r}'),
         (not parameter.startswith('/'), f'recordParameter is a parameter name, never {parameter!r}')) if off]
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:503: in test_a_blank_region_is_refused_where_the_functions_own_is_blank_too
E   Failed: DID NOT RAISE PriceRefused
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_blank_region_is_refused_where_the_functions_own_is_blank_too
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** A blank region is refused where the functions own is blank too.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 438)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
