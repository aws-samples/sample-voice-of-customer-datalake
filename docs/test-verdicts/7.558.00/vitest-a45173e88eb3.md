---
item: 7.558.00
test: voc-datalake/lib/stacks/api-projects-participant-links.test.ts::ProjectsLambdaRole on voc-participants: a deleted project's links only > is the projects role's own policy, attached by it alone, the link's delete alone inline
digest: 9a7b979b201c23b627f831de2097e2cc18c787c429297197516e067d0534a330
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete removes its participant links (7.558.00, voc-mp-h, TENETS.md D5): the projects role's grant on voc-participants is a deleted project's links only: a keys-only Query of `PROJECT#*`, a DeleteItem of the key alone (inline), an UpdateItem naming `project_ids` alone, on the table itself, never an index, in a policy of the role's own.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-projects-participant-links.test.ts -t '^ProjectsLambdaRole on voc-participants: a deleted project'"'"'s links only > is the projects role'"'"'s own policy, attached by it alone, the link'"'"'s delete alone inline$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch
tree whose files were made equal to train 48's frozen tip 6e6183324 with its landing fix staged (the `tree` above, efe02c90).

## Break

The link's DeleteItem goes into the customer-managed policy, not the role's inline policy. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/api-projects-participant-links.ts
+++ b/voc-datalake/lib/stacks/api-projects-participant-links.ts
@@ -1,1 +1,1 @@
-  role.addToPolicy(keyScopedWriteStatement(participantsTable, ['DeleteItem'], PROJECT_LINK_PARTITIONS,
+  policy.addStatements(keyScopedWriteStatement(participantsTable, ['DeleteItem'], PROJECT_LINK_PARTITIONS,
```

## Red

```
   → expected [] to strictly equal [ { …(2) } ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-projects-participant-links.test.ts > ProjectsLambdaRole on voc-participants: a deleted project's links only > is the projects role's own policy, attached by it alone, the link's delete alone inline
AssertionError: expected [] to strictly equal [ { …(2) } ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/api-projects-participant-links.test.ts > ProjectsLambdaRole on voc-participants: a deleted project's links only > is the projects role's own policy, attached by it alone, the link's delete alone inline 1206ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

```
✓ lib/stacks/api-projects-participant-links.test.ts > ProjectsLambdaRole on voc-participants: a deleted project's links only > is the projects role's own policy, attached by it alone, the link's delete alone inline 1201ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

```
✓ lib/stacks/api-projects-participant-links.test.ts > ProjectsLambdaRole on voc-participants: a deleted project's links only > is the projects role's own policy, attached by it alone, the link's delete alone inline 1205ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test's own assertions on the synthesized stack, as it names its rule.
- **real_path**: the CDK app's own `grantProjectParticipantLinks` (lib/stacks/api-projects-participant-links.ts),
  synthesized with the projects API's stack and read from its template.
- **fails_on_break**: with the break above the test is red at its own `expect` (Red).
- **not_tautology**: the expected actions, attributes, partitions and resource shapes are the test's literals or the
  module's exported constants read from the template, not values computed by the code under test for itself.
- **stable_3x**: three green runs, each alone. The synth is deterministic.
- **runs_in_gate**: a `.test.ts` under lib/ in the vitest config's include, with no skip.
