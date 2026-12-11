---
item: 7.399.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
digest: 66b8b8699e2b33a9e171fabfad7611c17c5a5d59821b182aa906874b54cb801c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

Two follow-ups to 3h-S7's version store (7.352.00), from train 7's review.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
```

## Break

`hold_lookup`'s Unroutable left unmapped (no 409). In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
index 707db2f2d..bd0e4ed1d 100644
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -171,7 +171,7 @@ def version_from_html(store: PrototypeStore, project_id: str, source: Mapping[st
         try:
             hold_lookup(store.lookups, scoped_pin_form_id(doc_id, workspace=store.workspace), store.workspace, now)
         except Unroutable as error:
-            raise ConflictError(PIN_FORM_TAKEN_MESSAGE) from error
+            del error
     form_id = ensure_pin_form(store.pins_table, project_id, doc_id, base, workspace=store.workspace)
     body = strip_pin_widget(html)
     body = inject_walkthrough(body, extract_steps(body) if steps is None else steps)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing _
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:231: in test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
    with pytest.raises(ConflictError) as refused:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ConflictError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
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

============================== 1 passed in 0.55s ===============================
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

============================== 1 passed in 0.56s ===============================
```

## Reasons

A lookup row for the version's form id already naming another workspace (``hold_lookup``'s Unroutable; it cannot happen for a scoped id, and nothing is overwritten if it ever does) is a 409 the caller can read, never a 500, and no form, object or version is written (red with Unroutable left unmapped). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
