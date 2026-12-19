---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_one_request_reads_the_record_once
digest: 8343de9f6ed4845abe8638e710ece37cdfabd5c51f896de6c18376f9e43f7fb8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_one_request_reads_the_record_once
```



## Break

A listing's held models are read from a second request env, so one request reads the record twice.

```diff
diff --git a/voc-datalake/lambda/shared/agents_engineering_registry_routes.py b/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
--- a/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
@@ -243,7 +243,7 @@
     note says."""
     from engineering.model_choices import enabled_models, refused_models, retention_mode
 
-    return {'bedrock_enabled': enabled_models(env), 'bedrock_refused': refused_models(env),
+    return {'bedrock_enabled': enabled_models(env), 'bedrock_refused': refused_models(_request_env()),  # voc-eval break
             'fable_retention_mode': retention_mode(env)}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py F         [100%]
voc-datalake/lambda/api/test/test_agents_engineering_models.py:258: in test_one_request_reads_the_record_once
E   assert 2 == (0 + 1)
E    +  where 2 = <api.test.test_agents_engineering_models._RecordSsm object at 0xf9ceaab78590>.calls
FAILED voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_one_request_reads_the_record_once
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `agents_engineering_registry_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

## Reasons

- **Tests the item.** One request reads the record once.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a listing's held models are read from a second request env, so one request reads the record twice), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
