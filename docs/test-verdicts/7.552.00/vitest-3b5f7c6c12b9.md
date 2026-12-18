---
item: 7.552.00
test: voc-datalake/lib/stacks/core-stack.test.ts::DynamoDB TTL on the tables that expire rows > expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5)
digest: 09dbc27d398e221a25789ac6515c0141852539914a9357fa9ca0c661ae968b5a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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

voc-projects can expire rows on ttl, behind the core stack's -c enableProjectsTtl=true (option (a), decided on 2026-12-10); the deploy with the flag needs the owner's go

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-stack.test.ts -t '^DynamoDB TTL on the tables that expire rows > expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go \(D5\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 47's frozen tip (the `tree` above), with voc-lead's uncommitted landing fix (knip) overlaid, recorded at 0016572fe.

## Break

the CLI's string 'true' no longer turns the Projects table's TTL on

```diff
diff --git a/voc-datalake/lib/stacks/core-stack.ts b/voc-datalake/lib/stacks/core-stack.ts
--- a/voc-datalake/lib/stacks/core-stack.ts
+++ b/voc-datalake/lib/stacks/core-stack.ts
@@ -325,7 +325,7 @@
     // ws_repo.py, api/verification_fixture_provider.py). Rows kept on purpose (registries, pointers, projects, audit)
     // carry none. Read once, only `true`/'true' (CLI context arrives as a string): anything else is off, today's table.
     const projectsTtlContext: unknown = this.node.tryGetContext('enableProjectsTtl');
-    const projectsTtl = projectsTtlContext === true || projectsTtlContext === 'true';
+    const projectsTtl = projectsTtlContext === true || projectsTtlContext === 'True';  // voc-eval break
     this.projectsTable = this.createEncryptedTable('ProjectsTable', 'voc-projects',
       projectsTtl ? { timeToLiveAttribute: 'ttl' } : {});
     this.addKeyPairIndex(this.projectsTable, { indexName: 'gsi1-by-type', keyPrefix: 'gsi1' });
```

## Red

```
 ❯ lib/stacks/core-stack.test.ts (57 tests | 1 failed | 56 skipped) 1779ms
   ❯ DynamoDB TTL on the tables that expire rows (3)
     × expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5) 1775ms
 Test Files  1 failed (1)
      Tests  1 failed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-stack.test.ts > DynamoDB TTL on the tables that expire rows > expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5)
AssertionError: with the flag on, Projects must expire on `ttl`: else expired review links keep their audience's addresses and reviewer rate rows their email digests (TENETS.md D5). Change this case, docs/deployment.md and the header of lambda/api/verification_fixture_provider.py together.: expected undefined to strictly equal { AttributeName: 'ttl', Enabled: true }
- Expected:
+ Received:
 ❯ lib/stacks/core-stack.test.ts:1425:9
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-stack.test.ts > DynamoDB TTL on the tables that expire rows > expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5) 1162ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/core-stack.test.ts > DynamoDB TTL on the tables that expire rows > expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5) 995ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/core-stack.test.ts > DynamoDB TTL on the tables that expire rows > expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5) 933ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

## Reasons

- **Tests the item.** Expires Projects rows on the `ttl` attribute with enableProjectsTtl: expired review links and reviewer rate rows go (D5).
- **Real path.** The real core stack synthesized (lib/stacks/core-stack.ts) with and without -c enableProjectsTtl=true, the Projects table's TimeToLiveSpecification read from the template; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the CLI's string 'true' no longer turns the Projects table's TTL on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.552.00, taken for voc-eval/248 (voc-eval's 19:13 split (agreed 19:13), which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
