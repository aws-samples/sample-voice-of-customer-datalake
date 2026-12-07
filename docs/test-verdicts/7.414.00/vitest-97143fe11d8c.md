---
item: 7.414.00
test: voc-datalake/lib/stacks/api-projects-per-workspace.test.ts::the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true
digest: 89d8c4f2d36415944d5565ad6ee691513b45e59beb6b4aa43755fef485185e97
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
     × is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 928ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true
AssertionError: expected false to be true // Object.is equality
- Expected
+ Received
- true
+ false
 ❯ lib/stacks/api-projects-per-workspace.test.ts:33:36
```

The failure is the test's own expectation, shown above.

## Green

After `api-projects-switch.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 1173ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 1179ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-projects-per-workspace.test.ts > the web app's projects switch > is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true 1167ms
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
