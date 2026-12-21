---
item: 7.625.00
change: retire voc-datalake/lambda/processor/test/test_large_message.py::test_the_widest_review_is_past_the_old_limit_and_within_the_new
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: d3e333ea6c57546fdc57ef37f7054294abe057f9
---

## Reasons

a test of the test's own constants: it measures a review it builds against the file's OLD_LIMIT, LIMIT and MAX_TEXT, so no product line decides it; it stays in the file as its siblings' guard, and the product's limits are held by test_sqs_queue_limit.py's MAX_MESSAGE_BYTES records; voc-eval, who recorded it, rejected it
