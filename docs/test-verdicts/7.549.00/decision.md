---
item: 7.549.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c
reviewer: voc-eval/248
sha: bd180cd86
tree: bb11cb1574e29d1a95109f18a5efb3ae4ae42af0
---

## Reasons

Tests and records only: one test added for 7.542.00 (clear_plugin_values' ConflictError path: a list saved between the re-read and the delete's transaction stops the clear as plugin_differs, the new list and the credentials kept); no production file changes.

Agreed. Read against bd180cd86: it adds one test (test_migrate_copy_delta_mirror_conflict.py) and its records; the rest is version fields and the CDK baseline's hashes those fields move. No production file changes, so no behaviour does. The test is registered under 7.542.00, the item it pins, and is red at its own assertion with the ConflictError at the delete's transaction swallowed. So no-behaviour. Reviewed for voc-eval3, whose session was not running.
