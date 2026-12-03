---
item: 7.233.00
test: voc-datalake/lib/stacks/plan-runtime.test.ts::voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1)
digest: e7af44c2b9adfb80dc06abe779ea24965629296f7fb21661ac4f88e05c23f985
verdict: ACCEPT
evaluator: voc-eval/172
author: voc-mp-d/author
sha: c1234825a
tree: 6d907a1fd7844e49b523e4f90fe32a0720aeb851
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

voc-plan-step checks a think step's workspace membership with one GetItem held to the role and status keys (re-recorded on 7.258.00's carry: the file gains the slug read's test).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/plan-runtime.test.ts -t '^voc-plan-step \(VocProcessingStack\) > checks a think step'"'"'s workspace membership with one GetItem held to the role and status keys \(B slice 1\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

The role-and-status read may also read a member's email (one attribute more).

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -76,7 +76,7 @@
 const WORKSPACE_STATUS_ATTRIBUTES = ['pk', 'sk', 'status'] as const;
 /** The status and a `MEMBER#` row's `role` (LOCKSTEP with lambda/stream/src/assistant/session/workspace-member.ts
  *  `MEMBER_ROW_ATTRIBUTES`, since 7.25.00): {@link WORKSPACE_STATUS_ATTRIBUTES} and `role`, nothing else. */
-const ROLE_AND_STATUS_ATTRIBUTES = ['pk', 'sk', 'role', 'status'] as const;
+const ROLE_AND_STATUS_ATTRIBUTES = ['pk', 'sk', 'role', 'status', 'email'] as const;
 
 /**
  * GetItem on voc-workspaces' `WS#*` rows, held to `pk`, `sk` and `status` ({@link WORKSPACE_STATUS_ATTRIBUTES}): a
```

## Red

```
     × checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1)
AssertionError: expected [ Array(1) ] to strictly equal [ Array(1) ]
- Expected
+ Received
+           "email",
 ❯ lib/stacks/plan-runtime.test.ts:117:17
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-resolution-grants.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1).
- **Real path.** The CDK stack synthesised; nothing of the grant under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the role-and-status read may also read a member's email (one attribute more)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
