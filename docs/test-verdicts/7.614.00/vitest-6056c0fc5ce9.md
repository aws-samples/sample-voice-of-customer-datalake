---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement
digest: a181972c1dac1efbcacdb0749a33b67658da32e623ba34f8df47a81979e90549
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > says in the sentence that AWS keeps Fable'"'"'s request data up to 30 days, and that it accepts the agreement$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The sentence drops that AWS keeps Fable's request data up to 30 days.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -95,8 +95,7 @@
  * word: engineering-fable-retention.test.ts holds the two equal. `<region>` is the deployment's region.
  */
 export const FABLE_RETENTION_SENTENCE = 'This deployment sets Amazon Bedrock\'s data retention in <region> to '
-  + 'aws_review for the whole account, which lets AWS review prompts and responses for abuse and keep Claude Fable '
-  + '5.2\'s request data (its inputs and outputs) within AWS for up to 30 days, so that Fable 5.2 can run. It also '
+  + 'aws_review for the whole account, which lets AWS review prompts and responses for abuse, so that Fable 5.2 can run. It also '
   + 'accepts Fable 5.2\'s model agreement. It never lowers the setting and leaves it as it is on removal. To leave the '
   + 'account\'s setting alone, deploy with -c engineeringFableRetention=false (Fable is then refused by name unless '
   + 'the account is already set).';
```

## Red

```
     × says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement
AssertionError: expected 'This deployment sets Amazon Bedrock\'…' to contain 'keep Claude Fable 5.2\'s request data…'
 ❯ lib/stacks/engineering-fable-retention.test.ts:271:38
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Says in the sentence that AWS keeps Fable's request data up to 30 days, and that it accepts the agreement.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the sentence drops that AWS keeps Fable's request data up to 30 days), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
