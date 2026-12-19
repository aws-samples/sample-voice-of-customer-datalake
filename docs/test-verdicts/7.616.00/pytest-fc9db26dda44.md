---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_every_api_reader_takes_the_record_read_at_request_time[registry-listing]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_every_api_reader_takes_the_record_read_at_request_time[registry-listing]'
```



## Break

The request env is the process env.

```diff
diff --git a/voc-datalake/lambda/engineering/model_choices.py b/voc-datalake/lambda/engineering/model_choices.py
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -70,7 +70,7 @@
     """(7.616.00) The Agents API's environment for one request, its ``ENGINEERING_FABLE_RETENTION`` the record read
     now (``RECORDS``: the parameter the env names, cached; else the env's own): built once per request and passed to
     every reader, so one request sees one value."""
-    return RECORDS.env_with_record(os.environ)
+    return dict(os.environ)  # voc-eval break
 
 
 def on_kiro(env: Mapping[str, str]) -> frozenset[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py F         [100%]
voc-datalake/lambda/api/test/test_agents_engineering_models.py:247: in test_every_api_reader_takes_the_record_read_at_request_time
voc-datalake/lambda/api/test/test_agents_engineering_models.py:211: in _registry_says_inherit
E   AssertionError: assert (True, {}, 'aws_review') == (False, {'glo...'}, 'inherit')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_every_api_reader_takes_the_record_read_at_request_time[registry-listing]
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `model_choices.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

## Reasons

- **Tests the item.** Every api reader takes the record read at request time.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the request env is the process env), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
