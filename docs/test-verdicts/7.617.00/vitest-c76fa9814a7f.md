---
item: 7.617.00
test: voc-datalake/lib/stacks/engineering-fable-price.test.ts::Fable 5.2's price read at deploy > hands its record to the runtime, the start and the delivery, and to the SSM record
digest: a5a44e564afa7c60ab7428a2627b3d35188ed9032ce970e15847381eea06e697
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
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



## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-price.test.ts -t '^Fable 5\.2'"'"'s price read at deploy > hands its record to the runtime, the start and the delivery, and to the SSM record$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The runtime takes the whole record, its why included.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-price.ts b/voc-datalake/lib/stacks/engineering-fable-price.ts
--- a/voc-datalake/lib/stacks/engineering-fable-price.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-price.ts
@@ -150,5 +150,5 @@
     description: 'What the Price List read found, or why it failed and the last good read kept, if any; '
       + 'readiness\'s Fable 5.2 price check says what to do',
   });
-  return { [PRICE_READ_ENV]: resource.getAttString('runtime') };
+  return { [PRICE_READ_ENV]: resource.getAttString('record') }; // voc-eval break
 }
```

## Red

```
     × hands its record to the runtime, the start and the delivery, and to the SSM record 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > hands its record to the runtime, the start and the delivery, and to the SSM record
AssertionError: expected [ { 'Fn::GetAtt': [ …(2) ] }, …(2) ] to strictly equal [ { 'Fn::GetAtt': [ …(2) ] }, …(2) ]
- Expected
+ Received
-       "runtime",
+       "record",
-       "runtime",
+       "record",
-       "runtime",
+       "record",
 ❯ lib/stacks/engineering-fable-price.test.ts:217:8
```

## Green

After `engineering-fable-price.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > hands its record to the runtime, the start and the delivery, and to the SSM record 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > hands its record to the runtime, the start and the delivery, and to the SSM record 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > hands its record to the runtime, the start and the delivery, and to the SSM record 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Hands its record to the runtime, the start and the delivery, and to the SSM record.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the runtime takes the whole record, its why included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
