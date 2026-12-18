---
item: 7.615.00
test: voc-datalake/lambda/shared/test/test_cloudfront_signing.py::TestWorkspaceObjectsAreSignedShort::test_the_deployments_objects_keep_their_ttl
digest: cf40da7c83566843033b3efecd718b70b68f7177ce8b4e449823480cbf289bba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_cloudfront_signing.py::TestWorkspaceObjectsAreSignedShort::test_the_deployments_objects_keep_their_ttl
```



## Break

The deployment's links are capped too.

```diff
diff --git a/voc-datalake/lambda/shared/scoped_keys.py b/voc-datalake/lambda/shared/scoped_keys.py
--- a/voc-datalake/lambda/shared/scoped_keys.py
+++ b/voc-datalake/lambda/shared/scoped_keys.py
@@ -45,7 +45,7 @@
 def link_seconds(key: str, seconds: int) -> int:
     """How long a signed link to object ``key`` lasts: ``seconds``, at most ``WORKSPACE_LINK_SECONDS`` for a
     workspace's object (a key under ``ws/``); the deployment's keep theirs."""
-    return min(seconds, WORKSPACE_LINK_SECONDS) if key.startswith(_WORKSPACE_OBJECTS) else seconds
+    return min(seconds, WORKSPACE_LINK_SECONDS)  # voc-eval break
 
 
 def named_in(message: dict[str, Any], workspace: WorkspaceScope | None) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py F             [100%]
voc-datalake/lambda/shared/test/test_cloudfront_signing.py:161: in test_the_deployments_objects_keep_their_ttl
E   AssertionError: assert 900 == 3600
E    +  where 900 = _expires_in('https://d111.cloudfront.net/avatars/persona_1.jpeg')
E    +    where _expires_in = <shared.test.test_cloudfront_signing.TestWorkspaceObjectsAreSignedShort object at 0xf0144c823ce0>._expires_in
FAILED voc-datalake/lambda/shared/test/test_cloudfront_signing.py::TestWorkspaceObjectsAreSignedShort::test_the_deployments_objects_keep_their_ttl
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `scoped_keys.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py .             [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py .             [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py .             [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** The deployments objects keep their ttl.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the deployment's links are capped too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
