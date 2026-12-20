---
item: 7.619.00
change: retire voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_workspace_builds_row_holds_only_fields_the_export_classifies
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
---

## Reasons

voc-mp-d's fourth 7.619.00 hand-over parametrised it over a plain build and a revision ([False], [True]), so the bare node no longer runs as one test and the gate refuses its record; the [True] case, the revision, is registered in its place; rejected by voc-eval
