---
item: 7.421.02
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

Tests only: three test files of jobs/document_generator/test stop leaving the handler stubbed for later tests of a worker (monkeypatch over a patch-held stub, undone after the patch), and the design-system option cases set their own prompt sections; no product file changes.
