---
item: 7.352.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
digest: 057452f406997f3ba5398dd5b3f73cc7188024b09aa09d4c788a2df4dea9f665
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
```

## Break

A workspace version's pin form claims no public lookup row: the `hold_lookup(store.lookups, …)` call in `shared/prototype_versions.py` replaced by `pass`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -169,7 +169,7 @@
     if store.workspace is not None:
         # The form's public lookup row first: once the form exists, its testers' pins route to this workspace.
         try:
-            hold_lookup(store.lookups, scoped_pin_form_id(doc_id, workspace=store.workspace), store.workspace, now)
+            pass
         except Unroutable as error:
             raise ConflictError(PIN_FORM_TAKEN_MESSAGE) from error
     form_id = ensure_pin_form(store.pins_table, project_id, doc_id, base, workspace=store.workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:413: in test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
E   AssertionError: assert None == 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E    +  where None = <built-in method get of dict object at 0xf5107f6f5840>('workspace_id')
E    +    where <built-in method get of dict object at 0xf5107f6f5840> = {}.get
E    +      where {} = <built-in method get of dict object at 0xf5107f584e00>('Item', {})
E    +        where <built-in method get of dict object at 0xf5107f584e00> = {'ResponseMetadata': {'RequestId': 'gsFOKHBOw0SGoKsP6JiKHhfMDoPp7doeotnYB6X2OUvcmx1m85bh', 'HTTPStatusCode': 200, 'HTT...n, 20 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +          where {'ResponseMetadata': {'RequestId': 'gsFOKHBOw0SGoKsP6JiKHhfMDoPp7doeotnYB6X2OUvcmx1m85bh', 'HTTPStatusCode': 200, 'HTT...n, 20 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'FORM#pf_1b46d37ea284c365', 'sk': 'META'})
E    +            where get_item = dynamodb.Table(name='workspaces').get_item
E    +            and   {'pk': 'FORM#pf_1b46d37ea284c365', 'sk': 'META'} = <function lookup_key at 0xf51084ce3060>('pf_1b46d37ea284c365')
FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `prototype_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

## Reasons

What it asserts: A save in A makes a form with A's own id and its public lookup row naming A; a tester's pin through the public submit lands in A's pin partition, never the deployment's, and A's member lists it. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a workspace version's pin form claims no public lookup row: the `hold_lookup(store.lookups, …)` call in `shared/prototype_versions.py` replaced by `pass`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.352.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.352.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.352.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.352.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
