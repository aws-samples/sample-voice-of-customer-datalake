---
item: 7.352.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_deployment_pin_forms_submit_stays_the_deployments
digest: 4f192bc0d9dce377899ea399432e644a6036de4bfb285f6151c7adcff85f8a5b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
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

A workspace prototype's testers' pins reach that workspace (part 3a of slice 3h-S7 of docs/multi-workspace.md's project plan; no production behaviour change for the deployment's prototypes, one more…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_deployment_pin_forms_submit_stays_the_deployments
```

## Break

A form id with no lookup row is refused instead of served as the deployment's: `route_public_id`'s `return None` for a missing row made `raise Unroutable` in `shared/workspace_routing.py`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_routing.py b/voc-datalake/lambda/shared/workspace_routing.py
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -121,7 +121,7 @@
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

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:412: in test_a_deployment_pin_forms_submit_stays_the_deployments
E   AssertionError: {'success': False, 'error': 'Form not found'}
E   assert 404 == 200
FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_deployment_pin_forms_submit_stays_the_deployments
========================= 1 failed, 1 warning in 1.00s =========================
```

## Green

After `workspace_routing.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: With the seam off, a deployment save makes the deployment's form (no lookup row); its pin is the deployment's. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a form id with no lookup row is refused instead of served as the deployment's: `route_public_id`'s `return None` for a missing row made `raise Unroutable` in `shared/workspace_routing.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.352.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.352.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.352.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.352.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
