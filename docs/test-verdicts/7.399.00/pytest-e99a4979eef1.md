---
item: 7.399.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
digest: c45df9947ec234b1926e18bb0a3054a8e0535bc588312f81d7e73bec7072d132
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

Two follow-ups to 3h-S7's version store (7.352.00), from train 7's review.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
```

## Break

`hold_lookup`'s Unroutable left unmapped (no 409). In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -171,7 +171,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:232: in test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
E   Failed: DID NOT RAISE ConflictError
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `prototype_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

## Reasons

A lookup row for the version's form id already naming another workspace (``hold_lookup``'s Unroutable; it cannot happen for a scoped id, and nothing is overwritten if it ever does) is a 409 the caller can read, never a 500, and no form, object or version is written (red with Unroutable left unmapped). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
