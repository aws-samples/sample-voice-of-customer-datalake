---
item: 7.614.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_with_no_recorded_mode_the_registry_says_unknown
digest: 01687fa07b4f12f0099af6a2ec5270c3538b1182b88aa272819eee9340e3f9a5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_with_no_recorded_mode_the_registry_says_unknown
```



## Break

The Registry's mode is blank when none is recorded.

```diff
diff --git a/voc-datalake/lambda/engineering/model_choices.py b/voc-datalake/lambda/engineering/model_choices.py
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -76,7 +76,7 @@
 def retention_mode(env: Mapping[str, str]) -> str:
     """(7.614.00) The account's data retention mode the deployment recorded (``unknown`` when none is), as the Registry
     says it beside ``refused_models``."""
-    return recorded_mode(env.get(FABLE_RETENTION_ENV, '')) or 'unknown'
+    return recorded_mode(env.get(FABLE_RETENTION_ENV, ''))  # voc-eval break
 
 
 def check(value: object, roles: Iterable[str], env: Mapping[str, str]) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py F         [100%]
voc-datalake/lambda/api/test/test_agents_engineering_models.py:135: in test_with_no_recorded_mode_the_registry_says_unknown
E   AssertionError: assert '' == 'unknown'
E     
E     - unknown
FAILED voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_with_no_recorded_mode_the_registry_says_unknown
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `model_choices.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

- **Tests the item.** With no recorded mode the registry says unknown.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the Registry's mode is blank when none is recorded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
