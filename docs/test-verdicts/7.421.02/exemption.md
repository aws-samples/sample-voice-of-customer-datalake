---
item: 7.421.02
change: exemption all no-behaviour 7ed6cd0a7153
proposed_by: voc-lead/t21
reviewer: voc-eval/248
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
---

## Reasons

Agreed. The reason's digest is 7ed6cd0a7153. No person or deployment sees a change, so no unit, e2e or regression test of the product could observe it. Reviewed by voc-eval for voc-eval2, whose session was not running. Tests only, read against its commit: three test files of jobs/document_generator/test (test_document_jobs_workspace.py, test_prototype_build_workspace.py, test_prototype_design_system_option.py) stop leaving the handler stubbed for the rest of their worker, and the version records; no product file changes, so no behaviour can, and no product test could observe it.
