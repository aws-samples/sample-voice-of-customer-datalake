---
item: 7.352.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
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
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:393: in test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
E   AssertionError: assert None == 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E    +  where None = <built-in method get of dict object at 0xfac97f898c40>('workspace_id')
E    +    where <built-in method get of dict object at 0xfac97f898c40> = {}.get
E    +      where {} = <built-in method get of dict object at 0xfac97f7202c0>('Item', {})
E    +        where <built-in method get of dict object at 0xfac97f7202c0> = {'ResponseMetadata': {'RequestId': 'dYD1qkI5ys035lSQkLbxHuRTWsI8g7jBG8SrqUez2xmC7bh1c7NV', 'HTTPStatusCode': 200, 'HTT...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +          where {'ResponseMetadata': {'RequestId': 'dYD1qkI5ys035lSQkLbxHuRTWsI8g7jBG8SrqUez2xmC7bh1c7NV', 'HTTPStatusCode': 200, 'HTT...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'FORM#pf_1b46d37ea284c365', 'sk': 'META'})
E    +            where get_item = dynamodb.Table(name='workspaces').get_item
E    +            and   {'pk': 'FORM#pf_1b46d37ea284c365', 'sk': 'META'} = <function lookup_key at 0xfac984e6fd70>('pf_1b46d37ea284c365')
FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
```

## Green

After `prototype_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: A save in A makes a form with A's own id and its public lookup row naming A; a tester's pin through the public submit lands in A's pin partition, never the deployment's, and A's member lists it. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a workspace version's pin form claims no public lookup row: the `hold_lookup(store.lookups, …)` call in `shared/prototype_versions.py` replaced by `pass`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.352.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.352.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.352.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.352.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
