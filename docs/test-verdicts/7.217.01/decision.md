---
item: 7.217.01
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/123
sha: e60e59184
tree: 862d772b2e71e1125d6e6933e3c0e0643428151d
---

## Reasons

Tooling only: six fixes to the roadmap gate (scripts/feature_gate/: the stage-0 guard; a helper module imported from its package in the pytest digest; the mock list in a file of its own that no digest reads; the drives field for files a test runs through a subprocess, with a review hint; the stream suite's vitest config as test tooling) and to scripts/check-version.mjs (the package locks). No product root changes (no app code, route, stored data or stack); the one e2e change moves MOCK_SPEC_NAMES to its own file unchanged, which changes no spec the mock run takes.

Agreed. The staged tree is 9f776afc6's own (862d772b). Its code is the roadmap gate (scripts/feature_gate/), scripts/check-version.mjs, scripts/mock-e2e.sh's one path line and the e2e support's mock list. The rest is the docs, the CHANGELOG, the six version files, the baseline's four template hashes (which move with the version) and the registry. No product root changes. The mock list moves unchanged: the 52 names in e2e/lib/mock-specs.ts are env.ts's at e60e59184, in the same order, and env.ts now imports them, so the mock run takes the same specs.
