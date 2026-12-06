---
item: 7.356.01
change: exemption all no-behaviour f5f713466926
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
---

## Reasons

Agreed. The reason's digest is f5f713466926. Against its parent in the train (1d7e69003, 7.356.00), the release
changes only:
- two mutation tests (`lambda/api/test/test_projects_mutation_1266_2671.py`, `lambda/api/test/test_feedback_form_handler_mutation.py`);
- the CHANGELOG, the registry, this item's decision record and the version files;
- `voc-datalake/lib/test-support/baseline.json`, the template hashes.

None of these is under a product root, so the release changes nothing a person or a deployment runs, and its review is
this exemption. Its two registered tests are judged and accepted all the same, each red on a break of the code it pins:
- a copy that keeps the pin form id;
- the stored pin logged without its form's id.

One nit for the registry's author, not a reason to refuse: the item's title and this reason still name voc-mp-g's
working numbers, 7.314.00 and 7.315.00, which landed as 7.351.00 and 7.352.00.
