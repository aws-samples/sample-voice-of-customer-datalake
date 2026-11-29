---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
digest: 28abe39af28c5bbddbd3c758a305520f931c744794b89c2929ebd7a5b3a7d99e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/s3b
sha: 431b352de
tree: 449212805cd82954d39ea16c43ef780d9d677533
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

A re-evaluation: 7.137.00 changed this test's expected extract counter key from the UTC minute's to `#LAST` (the
rolling window's row), which moved its digest. The command was run on a scratch tree at 74efdaecb plus 7.137.00's
staged lambda files, each checked byte-equal with `cmp`. `-c`, `--rootdir` and the node id point into that tree
(`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The extract's rolling-window row (the key this release changed) loses its workspace, in the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -719,7 +719,7 @@
     ``EXTRACT_WINDOW``, 7.137.00: the UTC calendar minute let 12:00:59.9 and 12:01:00.1 both pass) and its count of
     ``now``'s UTC day, and the person's of that day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
+    return (({'pk': scoped_pk(None, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
              EXTRACTS_PER_MINUTE),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
```

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
_ test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments _
<scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py:527: in test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
E   AssertionError: assert ['PRODUCTX#PR...d#2026-11-28'] == ['WS#ws_01JC3...d#2026-11-28']
E     
E     At index 0 diff: 'PRODUCTX#PROJECT#proj_20261128090000_aaaa0000#LAST' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PRODUCTX#PROJECT#proj_20261128090000_aaaa0000#LAST'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
============================== 1 passed in 0.47s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
============================== 1 passed in 0.46s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_every_key_and_counter_takes_the_workspace_and_none_is_exactly_the_deployments
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: it lists every product key and counter for a workspace and for none, and asserts each exactly:
  the workspace's prefix, or the deployment's bare key. That is the item's boundary.
- **real_path**: it calls the real key builders (`extract_counter_keys`, `source_row_key` and the rest); there are no
  fakes.
- **fails_on_break**: with the rolling-window row unscoped, the workspace's first key is the deployment's. That is
  red at its own assertion.
- **not_tautology**: the expected keys are the test's literal strings, never built by the code under test.
- **stable_3x**: three green runs, 1 passed each. The time is a fixed `now`.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
