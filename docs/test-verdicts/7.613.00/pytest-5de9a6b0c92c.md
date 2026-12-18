---
item: 7.613.00
test: voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py::test_an_iat_is_accepted_up_to_the_leeway_and_refused_past_it[iat-at-the-leeway]
digest: c17dbcdd82f84b8ef4255965a5de6252c899b0968a230006c3b41e3c0c6bdbd9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py::test_an_iat_is_accepted_up_to_the_leeway_and_refused_past_it[iat-at-the-leeway]'
```



## Break

An iat exactly the leeway ahead is refused (>= for >).

```diff
diff --git a/voc-datalake/lambda/shared/mcp_oauth_jwt.py b/voc-datalake/lambda/shared/mcp_oauth_jwt.py
--- a/voc-datalake/lambda/shared/mcp_oauth_jwt.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_jwt.py
@@ -171,7 +171,7 @@
     expires_at = _numeric(claims, 'exp')
     if expires_at <= now:
         raise InvalidToken('expired')
-    if _numeric(claims, 'iat') > now + IAT_LEEWAY_SECONDS:
+    if _numeric(claims, 'iat') >= now + IAT_LEEWAY_SECONDS:  # voc-eval break
         raise InvalidToken('issued in the future')
     _check_audience(claims, config.resource)
     scope = claims.get('scope')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py F                  [100%]
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py:216: in test_an_iat_is_accepted_up_to_the_leeway_and_refused_past_it
E   AssertionError: assert (None, 'issued in the future') == ('sub-alice', None)
E     
E     At index 0 diff: None != 'sub-alice'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py::test_an_iat_is_accepted_up_to_the_leeway_and_refused_past_it[iat-at-the-leeway]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `mcp_oauth_jwt.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py .                  [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py .                  [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py .                  [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** An iat is accepted up to the leeway and refused past it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an iat exactly the leeway ahead is refused (>= for >)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's flaky-test causes (e795fb958..9230f5b79, pre-judged GO) at ab80989d4.
