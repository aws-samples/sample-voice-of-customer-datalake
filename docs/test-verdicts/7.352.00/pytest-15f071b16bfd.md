---
item: 7.352.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
```

## Break

A workspace version's pin form claims no public lookup row: the `hold_lookup(store.lookups, …)` call in `shared/prototype_versions.py` replaced by `pass`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
index f64fc96ef..052a6ea10 100644
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -165,7 +165,7 @@ def version_from_html(store: PrototypeStore, project_id: str, source: Mapping[st
     doc_id = versioned_document_id(project_id, PROTOTYPE_TYPE, allocation_id)
     if store.workspace is not None:
         # The form's public lookup row first: once the form exists, its testers' pins route to this workspace.
-        hold_lookup(store.lookups, scoped_pin_form_id(doc_id, workspace=store.workspace), store.workspace, now)
+        pass
     form_id = ensure_pin_form(store.pins_table, project_id, doc_id, base, workspace=store.workspace)
     body = strip_pin_widget(html)
     body = inject_walkthrough(body, extract_steps(body) if steps is None else steps)
```

## Red

The test file run on this break (2 failed, 33 passed); this test's section, red at its own assertion:

```
_ test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace __
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:393: in test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
    assert lookups.get_item(Key=lookup_key(own)).get('Item', {}).get('workspace_id') == WS_A
E   AssertionError: assert None == 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E    +  where None = <built-in method get of dict object at 0xfab1da054780>('workspace_id')
E    +    where <built-in method get of dict object at 0xfab1da054780> = {}.get
E    +      where {} = <built-in method get of dict object at 0xfab1da07d600>('Item', {})
E    +        where <built-in method get of dict object at 0xfab1da07d600> = {'ResponseMetadata': {'RequestId': 'TGgA8fTp9TUiU0GiZUfYor4LEUcpR2tvPg9nm8O6q5DJUgT54nqJ', 'HTTPStatusCode': 200, 'HTT...n, 06 Dec 2026 12:00:05 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +          where {'ResponseMetadata': {'RequestId': 'TGgA8fTp9TUiU0GiZUfYor4LEUcpR2tvPg9nm8O6q5DJUgT54nqJ', 'HTTPStatusCode': 200, 'HTT...n, 06 Dec 2026 12:00:05 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'FORM#pf_1b46d37ea284c365', 'sk': 'META'})
E    +            where get_item = dynamodb.Table(name='workspaces').get_item
E    +            and   {'pk': 'FORM#pf_1b46d37ea284c365', 'sk': 'META'} = <function lookup_key at 0xfab1e3e84670>('pf_1b46d37ea284c365')

FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace
========================= 2 failed, 33 passed in 6.41s =========================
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

============================== 1 passed in 0.82s ===============================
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

============================== 1 passed in 0.81s ===============================
```

## Reasons

What it asserts: A save in A makes a form with A's own id and its public lookup row naming A; a tester's pin through the public submit lands in A's pin partition, never the deployment's, and A's member lists it. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a workspace version's pin form claims no public lookup row: the `hold_lookup(store.lookups, …)` call in `shared/prototype_versions.py` replaced by `pass`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
