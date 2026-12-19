---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_env_with_record_overlays_the_record_and_leaves_env_alone
digest: 48faa8b227f98c358c05fd025fe14198a0c66828c6ea0aa79f32b1df3904d830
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_env_with_record_overlays_the_record_and_leaves_env_alone
```



## Break

The request's env is not given the record.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
--- a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
@@ -131,4 +131,4 @@
     def env_with_record(self, env: Mapping[str, str]) -> dict[str, str]:
         """A copy of ``env`` with ``ENGINEERING_FABLE_RETENTION`` the record (``record``): the one env a request passes
         to every reader, so one request sees one value."""
-        return {**env, FABLE_RETENTION_ENV: self.record(env)}
+        return dict(env)  # voc-eval break
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py F  [100%]
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py:262: in test_env_with_record_overlays_the_record_and_leaves_env_alone
E   AssertionError: assert {'ENGINEERING...TING': 'kept'} == {'ENGINEERING...TING': 'kept'}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'ENGINEERING_FABLE_RETENTION': 'aws_review'} != {'ENGINEERING_FABLE_RETENTION': 'inherit'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_env_with_record_overlays_the_record_and_leaves_env_alone
========================= 1 failed, 1 warning in 0.16s =========================
```

## Green

After `retention_record.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** Env with record overlays the record and leaves env alone.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the request's env is not given the record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
