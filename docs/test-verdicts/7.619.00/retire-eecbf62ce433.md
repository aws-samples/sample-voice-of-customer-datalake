---
item: 7.619.00
change: retire voc-datalake/lambda/api/test/test_projects_ai_assists.py::TestAnAssistsSelectionIsChecked::test_empty_wizard_filters_read_the_projects_saved_ones[autofill_prfaq_questions]
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: f4e0c9ce34af67a8e87a7069d11bfafcfe9aca87
tree: b8f070d43c753a7af2898e05808b7bf7613ad676
---

## Reasons

7.620.00 parametrises the test over the wizard's none-sent values ({} and null): its cases are [sent0-<assist>] and [sent1-<assist>], registered under 7.620.00; the old id is in no test file and voc-eval, who recorded it, rejected it
