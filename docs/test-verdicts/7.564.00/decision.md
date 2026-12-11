---
item: 7.564.00
change: kind feature -> fix
proposed_by: voc-mp-h/author
reviewer: voc-eval/248
sha: 36dd9f74d
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
---

## Reasons

A fix: a link POST whose project's delete began after its gate created people before its links were taken back. The route now reads the project again before its intake and answers 404 first. Its regression test is test_participant_links_race.py's, red before the fix (the person was created).
