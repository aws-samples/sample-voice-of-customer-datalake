---
item: 7.370.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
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

A selected pin is marked and replied to in the form it was listed from (3h-S7 follow-up: train 7's landing review, WARN findings 2 and 3).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
```

## Break

A listed pin is stamped with the deployment's formula for its form, not its version's own form: `_pins_of`'s `'form_id': form_id` made `prototype_pins.pin_form_id(entry['document_id'])` in `shared/prototype_feedback.py` (the bug this release fixes, train 7's WARN finding 3). In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_feedback.py b/voc-datalake/lambda/shared/prototype_feedback.py
index 9523f2ebe..f520ae4b1 100644
--- a/voc-datalake/lambda/shared/prototype_feedback.py
+++ b/voc-datalake/lambda/shared/prototype_feedback.py
@@ -238,7 +238,7 @@ def _pins_of(pins_table: Any, read: list[dict[str, Any]], forms: Mapping[str, st
         listed = prototype_pins.list_pins(pins_table, form_id, status, workspace=workspace)
         if len(listed) >= prototype_pins.MAX_PINS_LISTED:
             cut.append({**entry, 'reason': CUT_REASON_PIN_CAP})
-        pins += [{**pin, **entry, 'form_id': form_id} for pin in listed]
+        pins += [{**pin, **entry, 'form_id': prototype_pins.pin_form_id(entry['document_id'])} for pin in listed]
     return pins, cut
 
 
```

## Red

The test file(s) run on this break (1 red, this one); this test's section, red at its own assertion:

```
_ test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula _
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:173: in test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
    assert accepted == [{'pin_id': pin_id, 'form_id': form_id, 'document_id': version['document_id'], 'version': 1}]
E   AssertionError: assert [{'pin_id': '...'version': 1}] == [{'pin_id': '...'version': 1}]
E     
E     At index 0 diff: {'pin_id': 'pin_20261115090000000000abc123', 'form_id': 'pf_bcdb63b3f3f03ed4', 'document_id': 'prototype_636fb56e7fb1f6bea8bd', 'version': 1} != {'pin_id': 'pin_20261115090000000000abc123', 'form_id': 'pf_422b1fb6d18a58a7', 'document_id': 'prototype_636fb56e7fb1f6bea8bd', 'version': 1}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula
========================= 1 failed, 8 passed in 1.20s ==========================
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

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

A workspace version's row stores its own scoped pin form. A pin listed from that form, whose own row lacks a `form_id`, must be accepted by `selected_pins` with that form, so Apply marks and replies to it where it lives, never under the deployment's `pin_form_id(document_id)`. Real store over moto's tables, its expected form id the test's own `scoped_pin_form_id`. Red on this break: the accepted pin names the deployment formula's form. Dropping the stamp alone crashes in the product (KeyError), so it is not the evidence; restoring only the old fallback stays green, as it should, because the stamp still supplies the form. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
