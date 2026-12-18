---
item: 7.615.00
test: voc-datalake/lambda/shared/test/test_cloudfront_signing.py::TestWorkspaceObjectsAreSignedShort::test_a_workspace_object_lasts_at_most_the_workspace_link[avatar]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_cloudfront_signing.py::TestWorkspaceObjectsAreSignedShort::test_a_workspace_object_lasts_at_most_the_workspace_link[avatar]'
```



## Break

A CDN link under /ws/ not capped.

```diff
diff --git a/voc-datalake/lambda/shared/cloudfront_signing.py b/voc-datalake/lambda/shared/cloudfront_signing.py
--- a/voc-datalake/lambda/shared/cloudfront_signing.py
+++ b/voc-datalake/lambda/shared/cloudfront_signing.py
@@ -159,7 +159,7 @@
 
     seconds = ttl_seconds if ttl_seconds is not None else _default_ttl_seconds()
     # A workspace's object (its path ``/ws/{ws}/...``, as its key) is signed for at most WORKSPACE_LINK_SECONDS.
-    expires_at = datetime.now(UTC) + timedelta(seconds=link_seconds(urlsplit(url).path.lstrip('/'), seconds))
+    expires_at = datetime.now(UTC) + timedelta(seconds=seconds)  # voc-eval break
     try:
         return _signer().generate_presigned_url(url, date_less_than=expires_at)
     except Exception as e:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py F             [100%]
voc-datalake/lambda/shared/test/test_cloudfront_signing.py:154: in test_a_workspace_object_lasts_at_most_the_workspace_link
E   assert (3600, 600) == (900, 600)
E     
E     At index 0 diff: 3600 != 900
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_cloudfront_signing.py::TestWorkspaceObjectsAreSignedShort::test_a_workspace_object_lasts_at_most_the_workspace_link[avatar]
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `cloudfront_signing.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py .             [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py .             [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_cloudfront_signing.py .             [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **Tests the item.** A workspace object lasts at most the workspace link.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a CDN link under /ws/ not capped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
