---
item: 7.310.00
test: voc-datalake/lib/stacks/retention-defaults-seed.test.ts::a born deployment's platform retention defaults (3h-S12a: written, never inferred) > may only read its own stack, the table and the profiles row, put the platform row, use the key, and log
digest: d5af53567594099be7cab9df4163dc30a3fda821d11460363709888bcc57bd74
verdict: ACCEPT
evaluator: voc-eval/227
author: voc-mp-e/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M0c's born row: a deployment born on workspaces gets its platform retention row, empty and stripped, at its core stack's creation, written once by an inline custom resource held to its own reads and the row's put; never on an existing stack, an older table, a profile holding a window, or over a row already there; the readers then answer no window.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-defaults-seed.test.ts -t '^a born deployment'"'"'s platform retention defaults \(3h-S12a: written, never inferred\) > may only read its own stack, the table and the profiles row, put the platform row, use the key, and log$'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), with vitest. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

The seed's role may list stacks too.

```diff
diff --git a/voc-datalake/lib/stacks/retention-defaults-seed.ts b/voc-datalake/lib/stacks/retention-defaults-seed.ts
--- a/voc-datalake/lib/stacks/retention-defaults-seed.ts
+++ b/voc-datalake/lib/stacks/retention-defaults-seed.ts
@@ -52,7 +52,7 @@
     properties: { TableName: aggregatesTable.tableName, Release: appVersion() },
     grant: (seed) => {
       seed.addToRolePolicy(new iam.PolicyStatement({
-        actions: ['cloudformation:DescribeStacks'],
+        actions: ['cloudformation:DescribeStacks', 'cloudformation:ListStacks'],
         resources: [cdk.Aws.STACK_ID],
       }));
       seed.addToRolePolicy(new iam.PolicyStatement({
```

## Red

```
     × may only read its own stack, the table and the profiles row, put the platform row, use the key, and log 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > may only read its own stack, the table and the profiles row, put the platform row, use the key, and log
AssertionError: expected [ …(11) ] to strictly equal [ …(10) ]
- Expected
+ Received
+   "cloudformation:ListStacks",
 ❯ lib/stacks/retention-defaults-seed.test.ts:108:21
```

The failure is the test's own expectation, shown above.

## Green

After `retention-defaults-seed.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > may only read its own stack, the table and the profiles row, put the platform row, use the key, and log 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > may only read its own stack, the table and the profiles row, put the platform row, use the key, and log 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > may only read its own stack, the table and the profiles row, put the platform row, use the key, and log 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** May only read its own stack, the table and the profiles row, put the platform row, use the key, and log.
- **Real path.** VocCoreStack synthesized by the suite's core-stack fixture with the switch's prop, read as CloudFormation; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the seed's role may list stacks too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
