---
item: 7.372.00
test: voc-datalake/lambda/shared/test/test_workspace_routing.py::test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
digest: bbd5ddc3bd1f1d88a54ae358d108730d1b3a67102e30285774593252b9ba364c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -160,7 +160,7 @@
 def claim_lookup(table: Any, form_id: str, scope: WorkspaceScope, at: str) -> None:
     """Write the lookup row of a new form of ``scope`` (a conditional put: an id already routed raises the
     ``ConditionalCheckFailedException``, nothing overwritten)."""
-    table.put_item(Item={**lookup_key(form_id), WORKSPACE_FIELD: scope.ws, 'created_at': at},
+    table.put_item(Item={**lookup_key(form_id), WORKSPACE_FIELD: scope.ws, 'created_at': at, 'claimed_by': 'projects'},
                    ConditionExpression='attribute_not_exists(pk)')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_routing.py F              [100%]
voc-datalake/lambda/shared/test/test_workspace_routing.py:233: in test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
E   AssertionError: assert {'claimed_by'...workspace_id'} <= {'created_at'...workspace_id'}
E     
E     Extra items in the left set:
E     'claimed_by'
FAILED voc-datalake/lambda/shared/test/test_workspace_routing.py::test_a_claims_request_names_only_the_attributes_iam_holds_its_put_to
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `workspace_routing.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_routing.py .              [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_routing.py .              [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_routing.py .              [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

## Reasons

The claim's real put request (the table faked at its edge) names no attribute outside the IAM list `PIN_FORM_LOOKUP_ATTRIBUTES`, read from the TypeScript source: its item, its condition's names. It asks for no returned values. So a field added to the claim fails here, not as an AccessDenied in AWS after the flip. Red on this break: the item carries `claimed_by`. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
