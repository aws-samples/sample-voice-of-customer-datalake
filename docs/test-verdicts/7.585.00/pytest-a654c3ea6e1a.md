---
item: 7.585.00
test: voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_workspaces_upload_still_goes
digest: fb2f91dcc0db2370cc95e363ba821153c275d2d5fb61f57858d323e5adbe76c8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The route split's slice C2 (docs/multi-workspace.md, the cut-over's precondition (e4), question 10): after the close, an S3 object outside ws/ is refused and kept.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_workspaces_upload_still_goes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once moved, a workspace's upload is no longer run in its workspace; it goes deployment-wide instead. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -308,1 +308,1 @@
-        return run(scope)
+        return run(None if scope is not None and _deployment_frozen() == "moved" else scope)  # voc-eval2 break
```

## Red

```
E   AssertionError: assert [{'file': 'ws...rocessed': 0}] == [{'file': 'ws...rocessed': 2}]
E     
E     At index 0 diff: {'file': 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/src/f.csv', 'items_processed': 0} != {'file': 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/src/f.csv', 'items_processed': 2}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_workspaces_upload_still_goes
============================== 1 failed in 0.38s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_workspaces_upload_still_goes
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (once moved, a workspace's upload is no longer run in its workspace; it goes deployment-wide instead.).
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `_routed_to_the_workspace`'s `assert result["results"] == [{"file": key, "items_processed": 2}]` fails: the deployment-wide run refuses the ws/ key unread (items_processed 0).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
