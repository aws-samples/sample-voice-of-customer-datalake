---
item: 7.625.00
test: voc-datalake/lambda/processor/test/test_large_message.py::test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
digest: 991e83f5a50fb3dfa2430947b48768fa0d09b22a15abf674daad1e62a074bb32
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: f1d0083ff4e6a72d0bcff0e0e6fd8300da97e93a
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_large_message.py::test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
```

## Reasons

- **The id names no test now.** voc-mp-d's outlier fix for 7.626.00 (voc-lead 12-21 18:58) took this test out of `voc-datalake/lambda/processor/test/test_large_message.py`. The file's tests are now:
  - `test_the_widest_review_is_past_the_old_limit_and_within_the_new`;
  - `test_the_widest_review_is_stored_whole`;
  - `test_a_failed_translation_stores_no_copy_of_the_text`;
  - `test_the_widest_a_real_source_sends_is_stored_its_translation_failed`;
  - `test_metadata_past_its_cap_is_refused_before_any_model_call`.
- **Its rule is replaced, not lost:** 7.626.00 refuses metadata past its cap at validation, before any model call (`test_metadata_size_cap.py`, and `test_large_message.py`'s new metadata test), and a failed translation stores no copy of the text. Those are registered under 7.626.00 and recorded on their own breaks.
- For voc-lead's retire.
