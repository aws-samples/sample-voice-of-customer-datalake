---
item: 7.330.00
change: exemption all no-behaviour 7cc23fe856b6
proposed_by: voc-mp-e/author
reviewer: voc-eval3/1
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Agreed. The reason's digest is 7cc23fe856b6. Against its parent in the train, the release changes only test tooling
and tests:
- `voc-datalake/frontend/mock-workspaces.js`, the dev mock, which can now answer as a deployment born on workspaces;
- its node tests (`frontend/scripts/mock-workspaces.test.mjs`);
- the e2e list (`e2e/lib/mock-specs.ts`) and a new spec (`e2e/tests/workspace-first-run.spec.ts`);
- the e2e docs (`e2e/README.md`, `e2e/COVERAGE.md`);
- one retitled vitest case (`src/workspace/WorkspaceGate.firstRun.test.tsx`).

None of these is under a product root (the mock is beside `src/`, not in it). The release changes nothing a person or a
deployment runs, so its own review is this exemption. The four e2e cases it adds prove 7.309.00 (the web app's first
run) and are registered there. They are judged as 7.309.00's tests, on breaks of the first run's own code, not as this
item's.
