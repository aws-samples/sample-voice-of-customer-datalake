---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_read_records_the_parts_the_region_and_when_they_were_published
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_read_records_the_parts_the_region_and_when_they_were_published
```



## Break

's Set up drawer, under "Before' made 'voc-eval' (line 125).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -122,7 +122,7 @@
 TIMEOUT_SECONDS: Final = 120
 #: Where the deploy output sends a person for what the runtime counts and what, if anything, to do (readiness knows the
 #: default and the operator's row; this resource knows neither).
-COUNTED: Final = ('Readiness\'s "Fable 5.2 price" check (in each automation\'s Set up drawer, under "Before it can '
+COUNTED: Final = ('Readiness\'s "Fable 5.2 price" check (in each automation\'voc-eval'
                   'run") says what the runtime prices Fable 5.2 at and what, if anything, to do.')
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:160: in test_a_read_records_the_parts_the_region_and_when_they_were_published
E   assert 'Read Fable 5...thing, to do.' == 'Read Fable 5...thing, to do.'
E     
E     Skipping 202 identical leading characters in diff, use -v to show
E     - utomation's Set up drawer, under "Before it can run") says what the runtime prices Fable 5.2 at and what, if anything, to do.
E     ?           ^^^ ^^^^^^^ ^^^^^^^^^^^^^^^^^^^^^^^^^^
E     + utomation'voc-evalrun") says what the runtime prices Fable 5.2 at and what, if anything, to do.
E     ?           ^^^^ ^ ^
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_read_records_the_parts_the_region_and_when_they_were_published
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** A read records the parts the region and when they were published.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('s Set up drawer, under "Before' made 'voc-eval' (line 125)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
