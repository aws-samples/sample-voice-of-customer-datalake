---
item: 7.613.00
test: voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py::test_a_token_is_expired_from_its_exp_second[exp-now]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py::test_a_token_is_expired_from_its_exp_second[exp-now]'
```



## Break

An exp equal to now is accepted (< for <=).

```diff
diff --git a/voc-datalake/lambda/shared/mcp_oauth_jwt.py b/voc-datalake/lambda/shared/mcp_oauth_jwt.py
--- a/voc-datalake/lambda/shared/mcp_oauth_jwt.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_jwt.py
@@ -169,7 +169,7 @@
     if client_id not in config.client_ids:
         raise InvalidToken('not an MCP client')
     expires_at = _numeric(claims, 'exp')
-    if expires_at <= now:
+    if expires_at < now:  # voc-eval break
         raise InvalidToken('expired')
     if _numeric(claims, 'iat') > now + IAT_LEEWAY_SECONDS:
         raise InvalidToken('issued in the future')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py F                  [100%]
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py:204: in test_a_token_is_expired_from_its_exp_second
E   AssertionError: assert ('sub-alice', None) == (None, 'expired')
E     
E     At index 0 diff: 'sub-alice' != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py::test_a_token_is_expired_from_its_exp_second[exp-now]
========================= 1 failed, 1 warning in 0.40s =========================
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
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_mcp_oauth_jwt.py .                  [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **Tests the item.** A token is expired from its exp second.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an exp equal to now is accepted (< for <=)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's flaky-test causes (e795fb958..9230f5b79, pre-judged GO) at ab80989d4.
