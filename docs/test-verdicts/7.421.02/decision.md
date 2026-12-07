---
item: 7.421.02
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: voc-eval/248
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
---

## Reasons

Tests only: three test files of jobs/document_generator/test stop leaving the handler stubbed for later tests of a worker (monkeypatch over a patch-held stub, undone after the patch), and the design-system option cases set their own prompt sections; no product file changes.

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. Tests only, read against its commit: three test files of jobs/document_generator/test (test_document_jobs_workspace.py, test_prototype_build_workspace.py, test_prototype_design_system_option.py) stop leaving the handler stubbed for the rest of their worker, and the version records; no product file changes, so no behaviour can, and no product test could observe it.
