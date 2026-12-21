---
item: 7.624.00
change: retire voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_a_bare_handler_import_is_the_ingestors_only_inside_its_folder
proposed_by: voc-lead
reviewer: voc-eval/248
sha: d66fc1a34
tree: 52057d52468500d07a9a28675fbf11ce3f594ad4
---

## Reasons

a test of a test: it runs the file's own scanner, so no product line decides it; it stays in the file as the guard's self-test; voc-eval2 rejected it
