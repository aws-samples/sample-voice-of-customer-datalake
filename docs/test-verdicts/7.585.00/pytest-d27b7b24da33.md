---
item: 7.585.00
test: voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_in_an_event_of_several_places_only_the_deployments_records_are_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_in_an_event_of_several_places_only_the_deployments_records_are_refused
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

In a mixed event, the refused deployment group no longer carries the deployment_moved reason. In the scratch tree:

```diff
--- a/voc-datalake/plugins/s3_import/ingestor/handler.py
+++ b/voc-datalake/plugins/s3_import/ingestor/handler.py
@@ -630,1 +630,1 @@
-            refused.append({"workspace_id": ws, "reason": answer.get("reason") or answer.get("status"),
+            refused.append({"workspace_id": ws, "reason": answer.get("status"),  # voc-eval2 break
```

## Red

```
E   AssertionError: assert {'status': 'p...ed': 2}], ...} == {'status': 'p...ed': 2}], ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'refused': [{'workspace_id': None, 'reason': 'refused', 'files': ['reviews/a.csv']}]} != {'refused': [{'workspace_id': None, 'reason': 'deployment_moved', 'files': ['reviews/a.csv']}]}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_in_an_event_of_several_places_only_the_deployments_records_are_refused
============================== 1 failed in 0.39s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_in_an_event_of_several_places_only_the_deployments_records_are_refused
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (in a mixed event, the refused deployment group no longer carries the deployment_moved reason.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The `assert result == {... "refused": [{"workspace_id": None, "reason": "deployment_moved", ...}]}` fails because the reason is now 'refused'.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
