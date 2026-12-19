---
item: 7.370.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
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

A selected pin is marked and replied to in the form it was listed from (3h-S7 follow-up: train 7's landing review, WARN findings 2 and 3).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
```

## Break

A listed pin is stamped with the deployment's formula for its form, not its version's own form: `_pins_of`'s `'form_id': form_id` made `prototype_pins.pin_form_id(entry['document_id'])` in `shared/prototype_feedback.py` (the bug this release fixes, train 7's WARN finding 3). In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_feedback.py b/voc-datalake/lambda/shared/prototype_feedback.py
--- a/voc-datalake/lambda/shared/prototype_feedback.py
+++ b/voc-datalake/lambda/shared/prototype_feedback.py
@@ -238,7 +238,7 @@
         listed = prototype_pins.list_pins(pins_table, form_id, status, workspace=workspace)
         if len(listed) >= prototype_pins.MAX_PINS_LISTED:
             cut.append({**entry, 'reason': CUT_REASON_PIN_CAP})
-        pins += [{**pin, **entry, 'form_id': form_id} for pin in listed]
+        pins += [{**pin, **entry, 'form_id': prototype_pins.pin_form_id(entry['document_id'])} for pin in listed]
     return pins, cut
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:176: in test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
E   AssertionError: assert [{'pin_id': '...'version': 1}] == [{'pin_id': '...'version': 1}]
E     
E     At index 0 diff: {'pin_id': 'pin_20261115090000000000abc123', 'form_id': 'pf_bcdb63b3f3f03ed4', 'document_id': 'prototype_636fb56e7fb1f6bea8bd', 'version': 1} != {'pin_id': 'pin_20261115090000000000abc123', 'form_id': 'pf_422b1fb6d18a58a7', 'document_id': 'prototype_636fb56e7fb1f6bea8bd', 'version': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `prototype_feedback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

## Reasons

A workspace version's row stores its own scoped pin form. A pin listed from that form, whose own row lacks a `form_id`, must be accepted by `selected_pins` with that form, so Apply marks and replies to it where it lives, never under the deployment's `pin_form_id(document_id)`. Real store over moto's tables, its expected form id the test's own `scoped_pin_form_id`. Red on this break: the accepted pin names the deployment formula's form. Dropping the stamp alone crashes in the product (KeyError), so it is not the evidence; restoring only the old fallback stays green, as it should, because the stamp still supplies the form. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.370.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.370.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
