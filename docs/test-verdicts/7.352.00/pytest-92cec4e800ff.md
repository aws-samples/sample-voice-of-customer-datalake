---
item: 7.352.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_pin_form_holds_its_public_lookup_row_once
digest: ffea0331bac80b5fe42cbc7f051079033fb9b369715b5151667afb882662f908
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

A workspace prototype's testers' pins reach that workspace (part 3a of slice 3h-S7 of docs/multi-workspace.md's project plan; no production behaviour change for the deployment's prototypes, one more…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_pin_form_holds_its_public_lookup_row_once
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

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_workspace_stores_pin_form_holds_its_public_lookup_row_once _______
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:229: in test_a_workspace_stores_pin_form_holds_its_public_lookup_row_once
    assert row is not None
E   assert None is not None
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_pin_form_holds_its_public_lookup_row_once
============================== 1 failed in 0.58s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.58s ===============================
```

## Reasons

What it asserts: The form's ``FORM#{id}`` lookup row names the workspace (the public submit routes its pins there); a replayed save holds it as it is; a row naming another workspace is never overwritten (Unroutable). Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a workspace version's pin form claims no public lookup row: the `hold_lookup(store.lookups, …)` call in `shared/prototype_versions.py` replaced by `pass`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (voc-mp-g's 7.370.00 to 7.372.00 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
