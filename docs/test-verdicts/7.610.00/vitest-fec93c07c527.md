---
item: 7.610.00
test: voc-datalake/lib/stacks/engineering-bus.test.ts::the engineering bus > lets each launcher tag an agent role's session with the four session tag keys and no other (7.608.00's role tag)
digest: 7088243433f224b82b4168a9208a309cda5bc7318d44a53658b9dd5596be67a6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-bus.test.ts -t '^the engineering bus > lets each launcher tag an agent role'"'"'s session with the four session tag keys and no other \(7\.608\.00'"'"'s role tag\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a session tag of the role's own key admitted In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime.ts
@@ -88,1 +88,1 @@
-const SESSION_TAGS = ['ws', 'run', 'agent', 'connection'];
+const SESSION_TAGS = ['ws', 'run', 'agent', 'connection', 'agent-role'];
```

## Red

```
 ❯ lib/stacks/engineering-bus.test.ts (42 tests | 1 failed | 41 skipped) 4207ms
   ❯ the engineering bus (42)
     × lets each launcher tag an agent role's session with the four session tag keys and no other (7.608.00's role tag) 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-bus.test.ts > the engineering bus > lets each launcher tag an agent role's session with the four session tag keys and no other (7.608.00's role tag)
AssertionError: expected [ …(28) ] to strictly equal [ …(28) ]
- Expected
+ Received
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
+       "agent-role",
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > lets each launcher tag an agent role's session with the four session tag keys and no other (7.608.00's role tag) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > lets each launcher tag an agent role's session with the four session tag keys and no other (7.608.00's role tag) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > lets each launcher tag an agent role's session with the four session tag keys and no other (7.608.00's role tag) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a session tag of the role's own key admitted).
- **real_path**: it drives the product's own code (engineering-runtime.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `expect(launches.map(...).data?.['ForAllValues:StringEquals'])).toStrictEqual(...)`, the trust statements' tag keys
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
