---
item: 7.624.00
test: voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check
digest: 7b83bf39a56b5c239a6a1653e204f91cba5a28a636af345493ff2b7f5c139521
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 52057d52468500d07a9a28675fbf11ce3f594ad4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_reread_is_a_duplicate.py::test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check
```

## Reasons

- **It does not test its claim.** The name says that within the hour the idempotency layer answers a review sent again *before* the duplicate check. The assertion is only `(len(items), llm.call_count) == (1, 1)`, and either layer alone gives that result.
- **No break of its rule turns it red at its assertion.** Each of these was run alone in a scratch tree on 7.624.00's working tree:
  - With the idempotency layer skipped (`_process_idempotent` runs `_process_and_write` directly), it passes: the duplicate check skips the second send.
  - With the duplicate check broken (`check_duplicate` always answers "not stored"), it passes: the idempotency layer replays the first outcome.
  - With both broken, the test errors at the fake model's second call (its `side_effect` holds one answer), not at its assertion.
- **What would make it a test of its claim:** assert what only the idempotency layer's answer shows. For example:
  - the second delivery's outcome is the first's replayed (`{'status': 'success', 'feedback_id': ...}`), not `skipped`/`duplicate`;
  - or the `DuplicatesSkipped` metric is never emitted.

  Either would go red with the idempotency layer skipped.
- **Its sibling** `test_a_review_sent_again_is_stored_once_and_enriched_once` holds the duplicate check's rule, and is recorded.
