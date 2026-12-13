---
item: 7.585.00
test: voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_deployment_object_is_refused_with_nothing_read_or_written[upload]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_deployment_object_is_refused_with_nothing_read_or_written[upload]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A refused deployment upload is no longer counted as IngestorDeploymentMoved. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -305,1 +305,1 @@
-        metrics.add_metric(name="IngestorDeploymentMoved", unit="Count", value=1)
+        metrics.add_metric(name="IngestorDeploymentFrozen", unit="Count", value=1)  # voc-eval2 break
```

## Red

```
E   AssertionError: expected call not found.
E   Expected: add_metric(name='IngestorDeploymentMoved', unit='Count', value=1)
E     Actual: add_metric(name='IngestorDeploymentFrozen', unit='Count', value=1)
E   
E   pytest introspection follows:
E   
E   Kwargs:
E   assert {'name': 'Ing...', 'value': 1} == {'name': 'Ing...', 'value': 1}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'name': 'IngestorDeploymentFrozen'} != {'name': 'IngestorDeploymentMoved'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_deployment_object_is_refused_with_nothing_read_or_written[upload]
============================== 1 failed in 0.38s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_upload_routing.py::TestOnceTheDeploymentMovedAnObjectOutsideWsIsRefusedAndKept::test_a_deployment_object_is_refused_with_nothing_read_or_written[upload]
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (a refused deployment upload is no longer counted as IngestorDeploymentMoved.).
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The result, objects, runs, s3 and queue asserts pass; `m.add_metric.assert_called_once_with(name="IngestorDeploymentMoved", ...)` then fails.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
