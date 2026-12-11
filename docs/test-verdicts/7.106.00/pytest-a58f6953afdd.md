---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
digest: 991d3b7fed07e043a4620e0bfed9b4e68ad8f66052aee6f594c80c897053ce82
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/s3b
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Every product-context row key and rate-limit counter takes the workspace (`WS#{ws}#…`), and with no workspace each
is exactly the deployment's key, so one workspace's counts and rows never meet another's.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
```

A re-evaluation: the test's file changed in 7.194.00 (3h-S8 threads the extract, so two tests that pinned its refusal
in a workspace are gone and one assertion now names `JOB_ROUTES`), which moved this test's digest. The command was run
on a scratch tree at 5d114b8f9 whose `voc-datalake/lambda` was made equal to 7.194.00's carried staged tree (`diff -rq`
empty, caches aside). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython
3.15.2.

## Break

The extract's rolling-window row loses its workspace, in the scratch tree. In 7.194.00's carry, `count_extract` was merged (7.135.00's rolling window kept, the workspace counters taken), and this row is the one both sides touched.

```diff
diff --git a/voc-datalake/lambda/shared/product_proposals.py b/voc-datalake/lambda/shared/product_proposals.py
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -716,7 +716,7 @@
     ``EXTRACT_WINDOW``, 7.135.00: the UTC calendar minute let 12:00:59.9 and 12:01:00.1 both pass) and its count of
     ``now``'s UTC day, and the person's of that day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
+    return (({'pk': scoped_pk(None, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
              ONE_PER_WINDOW),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
```

## Red

```
_ test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments _
<scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py:517: in test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
    assert [key['pk'] for key, _ in product_proposals.extract_counter_keys(P_A, 'sub-ed', now,
E   AssertionError: assert ['PRODUCTX#PR...d#2026-11-28'] == ['WS#ws_01JC3...d#2026-11-28']
E     
E     At index 0 diff: 'PRODUCTX#PROJECT#proj_20261128090000_aaaa0000#LAST' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PRODUCTX#PROJECT#proj_20261128090000_aaaa0000#LAST'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: it lists every product key and counter for a workspace and for none, and asserts each exactly:
  the workspace's prefix, or the deployment's bare key. That is the item's boundary.
- **real_path**: it calls the real key builders (`extract_counter_keys`, `source_row_key` and the rest); there are no
  fakes.
- **fails_on_break**: with the rolling-window row unscoped, the workspace's first key is the deployment's. That is
  red at its own assertion.
- **not_tautology**: the expected keys are the test's literal strings, never built by the code under test.
- **stable_3x**: three green runs. The time is a fixed `now`.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.106.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
