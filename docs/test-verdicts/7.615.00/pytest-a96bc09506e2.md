---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_data_explorers_preview_link_lasts_at_most_the_workspace_link_in_a_workspace
digest: 87350f19c9ee7cff4b027d5b16d7039035f3de25eea5893792e08f4f8785ab66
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_data_explorers_preview_link_lasts_at_most_the_workspace_link_in_a_workspace
```



## Break

The data explorer's preview link not capped.

```diff
diff --git a/voc-datalake/lambda/api/data_explorer_handler.py b/voc-datalake/lambda/api/data_explorer_handler.py
--- a/voc-datalake/lambda/api/data_explorer_handler.py
+++ b/voc-datalake/lambda/api/data_explorer_handler.py
@@ -361,7 +361,7 @@
         presigned_url = s3_client.generate_presigned_url(
             'get_object',
             Params={'Bucket': bucket_name, 'Key': key},
-            ExpiresIn=link_seconds(key, PREVIEW_URL_SECONDS),
+            ExpiresIn=PREVIEW_URL_SECONDS,  # voc-eval break
         )
         return {
             'content': presigned_url,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py F            [100%]
voc-datalake/lambda/api/test/test_workspace_link_seconds.py:91: in test_the_data_explorers_preview_link_lasts_at_most_the_workspace_link_in_a_workspace
E   assert [3600, 3600] == [900, 3600]
E     
E     At index 0 diff: 3600 != 900
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_data_explorers_preview_link_lasts_at_most_the_workspace_link_in_a_workspace
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `data_explorer_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

## Reasons

- **Tests the item.** The data explorers preview link lasts at most the workspace link in a workspace.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the data explorer's preview link not capped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
