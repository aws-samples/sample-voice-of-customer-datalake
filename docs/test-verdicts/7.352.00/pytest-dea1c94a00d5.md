---
item: 7.352.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_deployment_pin_forms_submit_stays_the_deployments
digest: 1b98dd3e9ac7317b247753bf5dc65491eb9c085d7fa0f4104bd5dcbbbc838c59
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace prototype's testers' pins reach that workspace (part 3a of slice 3h-S7 of docs/multi-workspace.md's project plan; no production behaviour change for the deployment's prototypes, one more…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_deployment_pin_forms_submit_stays_the_deployments
```

## Break

A form id with no lookup row is refused instead of served as the deployment's: `route_public_id`'s `return None` for a missing row made `raise Unroutable` in `shared/workspace_routing.py`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_routing.py b/voc-datalake/lambda/shared/workspace_routing.py
index 4af43e3af..74713c8ac 100644
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -115,7 +115,7 @@ def route_public_id(table: Any, form_id: str) -> RoutedWorkspace | None:
     ``RoutedWorkspace`` of an active workspace, else ``Unroutable``."""
     row = consistent_item(table, lookup_key(form_id))
     if row is None:
-        return None
+        raise Unroutable
     try:
         scope = scope_from_lookup(row)
     except ValueError as error:
```

## Red

The test file run on this break (1 failed, 26 passed); this test's section, red at its own assertion:

```
___________ test_a_deployment_pin_forms_submit_stays_the_deployments ___________
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:412: in test_a_deployment_pin_forms_submit_stays_the_deployments
    assert status == 200, answer
E   AssertionError: {'success': False, 'error': 'Form not found'}
E   assert 404 == 200

FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_deployment_pin_forms_submit_stays_the_deployments
========================= 1 failed, 26 passed in 5.78s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]

============================== 1 passed in 0.85s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

What it asserts: With the seam off, a deployment save makes the deployment's form (no lookup row); its pin is the deployment's. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a form id with no lookup row is refused instead of served as the deployment's: `route_public_id`'s `return None` for a missing row made `raise Unroutable` in `shared/workspace_routing.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
