---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_links_signed_shorter_already_stay_at_most_the_workspace_link
digest: 2c98bf2d5e76357023f3472847b3a896a7c27f0b09863c838ad654af214f5965
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_links_signed_shorter_already_stay_at_most_the_workspace_link
```



## Break

The product document's upload link is signed for an hour, over the workspace link.

```diff
diff --git a/voc-datalake/lambda/api/product_context.py b/voc-datalake/lambda/api/product_context.py
--- a/voc-datalake/lambda/api/product_context.py
+++ b/voc-datalake/lambda/api/product_context.py
@@ -75,7 +75,7 @@
 
 projects_table = get_projects_table()
 #: How long a source document's presigned upload (PUT) lasts; a workspace's at most WORKSPACE_LINK_SECONDS.
-SOURCE_UPLOAD_SECONDS: Final = 600
+SOURCE_UPLOAD_SECONDS: Final = 3600  # voc-eval break
 s3 = None
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py F            [100%]
voc-datalake/lambda/api/test/test_workspace_link_seconds.py:43: in test_the_links_signed_shorter_already_stay_at_most_the_workspace_link
E   AssertionError: assert 3600 <= 900
E    +  where 3600 = max(900, 900, 300, 600, 900, 3600)
E    +    where 900 = <module 'shared.export_jobs' from 'voc-datalake/lambda/shared/export_jobs.py'>.LINK_TTL_SECONDS
E    +    and   900 = <module 'shared.library_objects' from 'voc-datalake/lambda/shared/library_objects.py'>.UPLOAD_SECONDS
E    +    and   300 = <module 'shared.library_objects' from 'voc-datalake/lambda/shared/library_objects.py'>.DOWNLOAD_SECONDS
E    +    and   600 = <module 'settings_handler' from 'voc-datalake/lambda/api/settings_handler.py'>.UPLOAD_URL_TTL_SECONDS
E    +    and   900 = <module 's3_import_handler' from 'voc-datalake/lambda/api/s3_import_handler.py'>.WORKSPACE_UPLOAD_URL_SECONDS
E    +    and   3600 = <module 'product_context' from 'voc-datalake/lambda/api/product_context.py'>.SOURCE_UPLOAD_SECONDS
FAILED voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_links_signed_shorter_already_stay_at_most_the_workspace_link
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `product_context.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **Tests the item.** The links signed shorter already stay at most the workspace link.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the product document's upload link is signed for an hour, over the workspace link), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
