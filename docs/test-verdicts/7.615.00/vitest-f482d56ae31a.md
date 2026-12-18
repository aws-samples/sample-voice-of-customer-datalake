---
item: 7.615.00
test: voc-datalake/lib/stacks/engineering-kiro-session-policy.test.ts::only a Kiro session reads the Kiro key > a role not on Kiro reads it in no session, its policy or none
digest: 178a39fca2576983eb3d4ccaae4672c6a8cfc0f48ed20409e0af1a54543dc1fc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-kiro-session-policy.test.ts -t '^only a Kiro session reads the Kiro key > a role not on Kiro reads it in no session, its policy or none$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

Every agent role is granted the key, not only those on Kiro. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-kiro.ts
+++ b/voc-datalake/lib/stacks/engineering-kiro.ts
@@ -141,1 +141,1 @@
-  for (const role of harness.kiroRoles) {
+  for (const role of agentRoles.keys()) {
```

## Red

```
 ❯ lib/stacks/engineering-kiro-session-policy.test.ts (4 tests | 1 failed | 3 skipped) 1790ms
   ❯ only a Kiro session reads the Kiro key (4)
     × a role not on Kiro reads it in no session, its policy or none 1777ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > a role not on Kiro reads it in no session, its policy or none
AssertionError: expected [ true, false ] to strictly equal [ false, false ]
- Expected
+ Received
-   false,
+   true,
 ❯ lib/stacks/engineering-kiro-session-policy.test.ts:124:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > a role not on Kiro reads it in no session, its policy or none 1798ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > a role not on Kiro reads it in no session, its policy or none 1831ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > a role not on Kiro reads it in no session, its policy or none 1764ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (every agent role is granted the key, not only those on Kiro).
- **real_path**: it drives the product's own code (engineering-kiro.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` gets the hunter's session reading it.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
