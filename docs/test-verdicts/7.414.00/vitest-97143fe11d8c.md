---
item: 7.414.00
test: voc-datalake/lib/stacks/api-projects-per-workspace.test.ts::the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true
digest: 7e4db45cf576bf8327f1fa172aa14f014b5482e6662c596a4e3148ce56be91f4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Library page and an interview's Save to Library follow the projects' switch, and Save to Library no longer fails inside a workspace.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-projects-per-workspace.test.ts -t '^the web app'"'"'s projects switch > is on, with the ProjectsPerWorkspace output deploy\.sh reads, with -c workspacesNative=true$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 18's frozen tip (the `tree` above), recorded at a2c912d05.

## Break

The web app's projects switch is written off whatever workspacesNative says.

```diff
diff --git a/voc-datalake/lib/stacks/api-projects-switch.ts b/voc-datalake/lib/stacks/api-projects-switch.ts
--- a/voc-datalake/lib/stacks/api-projects-switch.ts
+++ b/voc-datalake/lib/stacks/api-projects-switch.ts
@@ -21,5 +21,5 @@
       description: 'Projects are per workspace (drives the frontend features.projectsPerWorkspace flag)',
     });
   }
-  return { projectsPerWorkspace: on };
+  return { projectsPerWorkspace: false };
 }
```

## Red

```
 ❯ lib/stacks/api-projects-per-workspace.test.ts (3 tests | 1 failed | 2 skipped) 251ms
   ❯ the web app's projects switch (3)
     × is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 240ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true
AssertionError: expected false to be true // Object.is equality
- Expected
+ Received
- true
+ false
 ❯ lib/stacks/api-projects-per-workspace.test.ts:33:36
     33|     expect(projectsFeature(stack)).toBe(true);
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 1295ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 1191ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 1203ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true.
- **Real path.** The real CDK API stack synthesised (`lib/stacks/`), its runtime config and outputs read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the web app's projects switch is written off whatever workspacesNative says), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
