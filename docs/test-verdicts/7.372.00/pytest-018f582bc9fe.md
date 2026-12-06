---
item: 7.372.00
test: voc-datalake/lambda/shared/test/test_workspace_routing.py::test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
digest: 5300a04e3f2e838474c9757b8c8193ffb7b52c027847b3fde37359ea3bfa1f2c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pin form lookup grant's put, held to the routing fields (3h-S7, a follow-up to 7.360.00 from its landing).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_routing.py::test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
```

## Break

The lookup claim writes a field outside the routing fields: `claim_lookup`'s item gains `'claimed_by': 'projects'` in `shared/workspace_routing.py`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_routing.py b/voc-datalake/lambda/shared/workspace_routing.py
index 4af43e3af..04af96c44 100644
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -134,7 +134,7 @@ def route_workspace_id(table: Any, ws: object) -> RoutedWorkspace:
 def claim_lookup(table: Any, form_id: str, scope: WorkspaceScope, at: str) -> None:
     """Write the lookup row of a new form of ``scope`` (a conditional put: an id already routed raises the
     ``ConditionalCheckFailedException``, nothing overwritten)."""
-    table.put_item(Item={**lookup_key(form_id), WORKSPACE_FIELD: scope.ws, 'created_at': at},
+    table.put_item(Item={**lookup_key(form_id), WORKSPACE_FIELD: scope.ws, 'created_at': at, 'claimed_by': 'projects'},
                    ConditionExpression='attribute_not_exists(pk)')
 
 
```

## Red

The test file(s) run on this break (1 of 50 red, this one); this test's section, red at its own assertion:

```
_____ test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to _____
voc-datalake/lambda/shared/test/test_workspace_routing.py:233: in test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
    assert set(kwargs['Item']) <= allowed
E   AssertionError: assert {'claimed_by'...workspace_id'} <= {'created_at'...workspace_id'}
E     
E     Extra items in the left set:
E     'claimed_by'

FAILED voc-datalake/lambda/shared/test/test_workspace_routing.py::test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
========================= 1 failed, 49 passed in 1.92s =========================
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

voc-datalake/lambda/shared/test/test_workspace_routing.py .              [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_routing.py .              [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_routing.py .              [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

The claim's real put request (the table faked at its edge) names no attribute outside the IAM list `PIN_FORM_LOOKUP_ATTRIBUTES`, read from the TypeScript source: its item, its condition's names. It asks for no returned values. So a field added to the claim fails here, not as an AccessDenied in AWS after the flip. Red on this break: the item carries `claimed_by`. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
