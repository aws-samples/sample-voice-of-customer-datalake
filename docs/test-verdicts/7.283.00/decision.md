---
item: 7.283.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: voc-eval/203
sha: beef518c6
tree: a31174418d36516f65d33faff1402da71822ab04
---

## Reasons

Tooling only: test_1 of test_engineering_kb_findings.py checks each of the shipped bundle's two mapper copies (it passed on either, so voc-eval could not record it); no code, skill or bundle change.

Agreed. `git diff --cached --stat HEAD` on a3117441 is test_engineering_kb_findings.py, the CHANGELOG, this record, the registry, the version files and the baseline: no code, skill or bundle change, so nothing a person or a run sees changes, in any layer. What it makes possible is accepted under 7.279.00: test_1 now holds each of the shipped bundle's two mapper copies apart, so taking the worked-example rule out of the mapper skill's `text` copy alone (its agent `instructions` keeping it) reddens it at its own assertion (`[True, True, False]`), where it passed on either copy before. The file's five other tests are re-recorded, each still red on its break.
