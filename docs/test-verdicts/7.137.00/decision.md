---
item: 7.137.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval/37
sha: d2d85fd36
tree: f669325b91410c54b89005bcef99e5200058f418
---

## Reasons

A bug fixed: the form preview window's resize check (a setTimeout) outlived the page, firing after a spec's environment was gone (4 unhandled ReferenceErrors that turned full validates red). The page now clears it on teardown and before the next resize; nothing a person does or sees changes. Its proof is a regression test, red before (a timer left pending).
