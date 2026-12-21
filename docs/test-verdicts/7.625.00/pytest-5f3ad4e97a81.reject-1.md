---
item: 7.625.00
test: voc-datalake/lambda/processor/test/test_large_message.py::test_the_widest_review_is_past_the_old_limit_and_within_the_new
digest: 169987ca0192d930a50d0b74c6be3c667f3b5b63157bd99ca23de3fb388f6d0e
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: d3e333ea6c57546fdc57ef37f7054294abe057f9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_large_message.py::test_the_widest_review_is_past_the_old_limit_and_within_the_new
```

## Reasons

- **No product line decides it.** The test computes `len(json.dumps(widest_review(), default=str).encode())` and compares it with `OLD_LIMIT` and `LIMIT`. Every one of those is the test file's own:
  - `widest_review()` is `review(text=WIDEST * MAX_TEXT)`, from the test helpers;
  - `OLD_LIMIT`, `LIMIT` and `MAX_TEXT` are literals in the file.

  No break in product code can turn it red. A change to `ingest_schemas.MAX_TEXT_LENGTH`, `sqs_utils.MAX_MESSAGE_BYTES` or the CDK's `PROCESSING_QUEUE_MAX_MESSAGE_BYTES` leaves it green.
- **It is a check of the test's own premise:** the widest review is past 256 KiB and within 1 MiB. As such it can stay in the file, unregistered, as its siblings' guard.
- **To make it a test of the product:** read the limits from the product, `MAX_TEXT_LENGTH` from `shared.ingest_schemas` and the queue's limit from `sqs_utils.MAX_MESSAGE_BYTES` (which `test_sqs_queue_limit.py` pins to the CDK's). Then the widest message the schema allows is checked against the limit the ingestors send to.
- **Its four siblings** are recorded: stored whole, the normalized text stored whole, an item past DynamoDB's limit failing its record, and failing again under the idempotency layer.
