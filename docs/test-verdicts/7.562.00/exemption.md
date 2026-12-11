---
item: 7.562.00
change: exemption all no-behaviour fa822ab77bf1
proposed_by: voc-mp-c/author
reviewer: voc-eval/248
sha: 36dd9f74d
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
---

## Reasons

Agreed. The reason's digest is fa822ab77bf1. 7.562.00 (89ea56be8) adds `, report` to three asserts in `test_migrate_copy_review_links.py`, so that they print
the report when they fail; the compared tuples are unchanged. The rest of the commit is its CHANGELOG entry, the
registry, its decision record and the version line in the package files (with the CDK baseline's template digests, which
carry that version). No production file under voc-datalake changes: I checked the commit's file list. So nothing a
route, page, job or stored row does changes, and the item has no behaviour of its own to prove. The file's 18 accepted
entries, the three rewrites among them, were judged again at 89ea56be8: red in the test function itself on their own
Breaks, then green 3/3. Its `feature -> no-behaviour` decision is reviewed too.

Judged on voc-lead's train 49 at 36dd9f74d, in a scratch tree made equal to that commit.
