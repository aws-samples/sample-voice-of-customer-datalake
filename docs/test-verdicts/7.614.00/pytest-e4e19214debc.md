---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_failures_notice_says_fable_runs_exactly_when_the_record_lets_it[read denied-Create]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_failures_notice_says_fable_runs_exactly_when_the_record_lets_it[read denied-Create]'
```



## Break

A failure's notice does not say Fable stays refused.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -552,7 +552,7 @@
 
 def _refused_as(mode: str, fix: str) -> str:
     """The notice's end when Fable stays refused: the mode recorded, then what to do."""
-    return f'recorded as {mode}. Fable stays refused: {fix}'
+    return f'recorded as {mode}. {fix}'  # voc-eval break
 
 
 def apply(make_client: Callable[[], Any], set_mode: bool, model_id: str, sleep: Callable[[float], object],
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:707: in test_a_failures_notice_says_fable_runs_exactly_when_the_record_lets_it
E   AssertionError: assert ('stays refused' in 'Not done (the read: AccessDeniedException); recorded as unknown. Run your usual full deploy (npm run deploy:infra wit...; with the switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to only read it.') is not False
E    +  where False = retention_set('unknown')
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_failures_notice_says_fable_runs_exactly_when_the_record_lets_it[read denied-Create]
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
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

## Reasons

- **Tests the item.** A failures notice says fable runs exactly when the record lets it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a failure's notice does not say Fable stays refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
