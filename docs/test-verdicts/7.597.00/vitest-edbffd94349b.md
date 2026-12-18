---
item: 7.597.00
test: voc-datalake/lib/stacks/dlq-alarms.test.ts::the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain
digest: 9cd8fda3c3ef3b55f9b98a29a6fd7a3ca0fb374011c1fd55c8c8833327c41112
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The owner's follow-up 3 (12-14, "Yes, all four"): an alert on mail waiting too long in the email intake queue, so a consumer that no longer receives (M3's manual hold not resumed, a deleted mapping) i…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/dlq-alarms.test.ts -t '^the email intake queue'"'"'s age alarm'"'"'s queue \(7\.597\.00\): only when the inbox exists > names the intake queue by the stack'"'"'s own name with -c inboundEmailDomain$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The alarm's intake queue is passed as the bare base name, not the stack's unique name. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/dlq-alarms.ts
+++ b/voc-datalake/lib/stacks/dlq-alarms.ts
@@ -323,2 +323,2 @@
-      ...(inboundEmailConfig(stack.node)
-        ? { OPS_ALERTS_INTAKE_QUEUE: uniqueName(EMAIL_INTAKE_QUEUE_BASE_NAME) } : {}),
+      ...(inboundEmailConfig(stack.node)
+        ? { OPS_ALERTS_INTAKE_QUEUE: EMAIL_INTAKE_QUEUE_BASE_NAME } : {}), // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/dlq-alarms.test.ts (27 tests | 1 failed | 26 skipped) 11ms
   ❯ the email intake queue's age alarm's queue (7.597.00): only when the inbox exists (2)
     × names the intake queue by the stack's own name with -c inboundEmailDomain 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 26 skipped (27)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain
AssertionError: expected 'voc-email-intake' to be 'voc-email-intake-u' // Object.is equality
Expected: "voc-email-intake-u"
Received: "voc-email-intake"
 ❯ lib/stacks/dlq-alarms.test.ts:353:72
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain 480ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain 503ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain 522ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

## Reasons

- **tests_item**: the test pins one of the intake age alarm's rules, the one the break above breaks (the alarm's intake queue is passed as the bare base name, not the stack's unique name.).
- **real_path**: it drives the product's own code (dlq-alarms.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(intakeQueueWith({ inboundEmailDomain: 'voc.example.com' })).toBe(`${EMAIL_INTAKE_QUEUE_BASE_NAME}-u`)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
