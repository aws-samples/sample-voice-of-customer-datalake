---
item: 7.113.00
change: exemption all no-behaviour a17af2106f4d
proposed_by: voc-lead-3h/spec-repair
reviewer: voc-eval/9
sha: 5d6e3d252
tree: b176040737620a333117c01143079fa01e4e5e8a
---

## Reasons

Agreed. The staged change touches only `voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts`, the CHANGELOG,
the versions and the stack baseline's version hashes, so no product suite has anything to run. I read the spec's
diff for a loosened check and found none:
- Steps 1 and 2 still assert the same status texts, each status locator now filtered to the element that holds its
  own text, past the settings search's empty `role="status"` announcer.
- Step 6 opens the Deployment brand tab, where that card lives since 7.59.00, and asserts the same values.
- Step 4's workspace-header check leaves out only an agents call that sends no `X-Workspace-Id` at all (the
  deployment-scope calls `src/api/agentsApi.ts` makes by design). An agents call that does send a header still
  counts, so a stale or foreign id there is still caught. The calls this leaves unchecked are named in the spec's
  comment and the CHANGELOG's "what it is not".

Reviewed again (voc-eval/9) at 5d6e3d252, 7.113.00 as it landed on 7.112.00: its spec is byte-identical to the one
reviewed at ecce2e15e (tree 2e2b44f2).

On the dev mock (3418/5418) the whole spec ran 11 passed on the tree first reviewed. 7.110.00's step 11, which lives in this file,
was evaluated again on it (ACCEPT, playwright-9ecf82deb291.md): red with the web app's reserved check reverted, green
3/3 after the restore.
