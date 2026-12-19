---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_denied_read_says_what_to_check_if_a_re_read_is_denied_too
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_denied_read_says_what_to_check_if_a_re_read_is_denied_too
```



## Break

`in` made `not in` (line 1056).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1087,7 +1087,7 @@
 
 #: (7.617.00) A denied call: a re-read clears one made while the role's policy propagates, not one denied for good.
 PRICE_DENIED_WHY: Final = 'GetProducts: AccessDeniedException'
-PRICE_DENIED: Final = ('If that read is denied too, something denies pricing:GetProducts in us-east-1 to the price '
+PRICE_DENIED: Final = ('If that read is denied too, something denies pricing:GetProducts not in us-east-1 to the price '
                        "resource's role (VocProcessingStack): its policy, a service control policy or a permissions "
                        'boundary. Allow it there, then read it again the same way.')
 #: (7.617.00) A record off its shape: edited by hand, written by an older release, or a defect of this one.
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:162: in test_a_denied_read_says_what_to_check_if_a_re_read_is_denied_too
E   AssertionError: assert 'If that read...the same way.' == 'If that read...the same way.'
E     
E     Skipping 55 identical leading characters in diff, use -v to show
E     - tProducts in us-east-1 to the price resource's role (VocProcessingStack): its policy, a service control policy or a permissions boundary. Allow it there, then read it again the same way.
E     + tProducts not in us-east-1 to the price resource's role (VocProcessingStack): its policy, a service control policy or a permissions boundary. Allow it there, then read it again the same way.
E     ?           ++++
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_denied_read_says_what_to_check_if_a_re_read_is_denied_too
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A denied read says what to check if a re read is denied too.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`in` made `not in` (line 1056)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
