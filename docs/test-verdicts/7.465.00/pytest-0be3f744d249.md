---
item: 7.465.00
test: voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address
digest: ac1d70c3c375393b838d76c9622f495afcad592347bcc446516e324a514aa6a0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3-4, the routes, R1: the deployment's API tokens and MCP grants are routed to default after M3's mark.
- `migration_routes.route_tokens`: each `MCPGTOKEN` / `TOKEN#{id}` row whose `workspace` is absent or null gets
  default's id by a conditional write (the row exists, its `workspace` still absent or null); one of another workspace,
  or holding a value that names none, is left as it is (`elsewhere`). Only the routing fields are read, never a
  secret's hash. A dry run writes nothing; a rerun routes nothing twice.
- The serving record: one page (a fixed count of rows) a record in `WS#{d}` / `MIGRATION#serving#tokens#{page}`, the
  migration key's HMAC of each serving row's routing fields only, and a closing `#end` record (its pages, `done`).
- It stops by name: the run's guard before each page (no write before it), a row changed between its read and its
  write, more pages than the cap; what a stopped page routed is recorded, the closing record left not done.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A marked deployment's address stays the deployment's once writes open. (Refitted at train 58, on the landing fix's tree 87e705c5, where the code under the old break moved: In base_webhook.py a delivery on the deployment's address ignores the cut-over's mark and stays deployment-wide once writes are open, so the shared secret still opens the old address.) In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -195,1 +195,1 @@
-    return _enabled_delivery(table, lambda: route_marked(table))
+    return False, None  # voc-eval2 break
```

## Red

```
___ test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address ____
<scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py:492: in test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address
    assert _call(handler, _delivery(None, SHARED)) == BAD_SIGNATURE
E   AssertionError: assert (200, {'statu...rocessed': 1}) == (401, {'error...d signature'})
E     
E     At index 0 diff: 200 != 401
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **tests_item**: once writes open, the deployment's shared secret no longer opens the old address.
- **real_path**: the github_issues webhook's own handler (`plugins/github_issues/webhook/handler.py`) over the shared `BaseWebhook` and its `_marked_delivery` (`plugins/_shared/base_webhook.py`), voc-workspaces a stand-in holding M3's mark and freeze rows, as the Lambda reads them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.465.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
