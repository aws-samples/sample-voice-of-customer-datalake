---
item: 7.625.00
change: retire voc-datalake/lambda/processor/test/test_large_message.py::test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: f1d0083ff4e6a72d0bcff0e0e6fd8300da97e93a
---

## Reasons

7.626.00's outlier fix replaces its rule: a failed translation stores no normalized_text copy and metadata over 192 KiB is refused at validation, held by test_large_message.py's, test_metadata_size_cap.py's and test_failed_translation_readers.py's 7.626.00 records; the test is in no file now; voc-eval, who recorded it, rejected it
