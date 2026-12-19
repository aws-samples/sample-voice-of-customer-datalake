---
item: 7.616.00
test: voc-datalake/lib/stacks/engineering-fable-retention-models.test.ts::the synth-time warning for models never checked under aws_review > warns of no custom model a check answered, by its id or its profile's
digest: cde7505bb4eb5c71965fd24eb7cfd8b772d0d33d91f414cfdccd92e2845c7f19
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention-models.test.ts -t '^the synth-time warning for models never checked under aws_review > warns of no custom model a check answered, by its id or its profile'"'"'s$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A profile id is not taken as its foundation model.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -193,7 +193,7 @@
 
 /** The foundation id of a model (a cross-region profile and its foundation model are one model). */
 function foundationOf(id: string): string {
-  return id.replace(/^(?:global|us|eu|apac)\./, '');
+  return id; // voc-eval break
 }
 
 /** Every model one of {@link AWS_REVIEW_CHECKED}'s checks answered, by its foundation id. */
```

## Red

```
     × warns of no custom model a check answered, by its id or its profile's 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of no custom model a check answered, by its id or its profile's
AssertionError: expected [ Array(1) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "voc:awsReviewUnchecked:customModels",
+ ]
 ❯ lib/stacks/engineering-fable-retention-models.test.ts:533:84
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of no custom model a check answered, by its id or its profile's 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of no custom model a check answered, by its id or its profile's 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of no custom model a check answered, by its id or its profile's 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Warns of no custom model a check answered, by its id or its profile's.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a profile id is not taken as its foundation model), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
