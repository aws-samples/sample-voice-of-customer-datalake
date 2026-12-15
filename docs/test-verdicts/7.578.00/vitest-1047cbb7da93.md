---
item: 7.578.00
test: voc-datalake/lib/stacks/dlq-alarms.test.ts::the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on
digest: 647768cd21ce6241ab519e5a91b371fda9f12bb3296ec031e15b8ae6e31f245e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2a: the engineering agents' writes are refused under M3's freeze, and M1 counts a live engineering run as busy (docs/multi-workspace.md, the cut-over mark's preconditions). Nothing changes before a freeze row or a mark exists, and only M3's script, its `run --apply` still refused, writes one.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/dlq-alarms.test.ts -t '^the freeze alarm'"'"'s engineering services \(3g3-c, slice 2a; only with -c engineeringAgents=true\) > sums the board'"'"'s and the broker'"'"'s failed freeze reads only when the engineering agents are on$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to 0cee5f603 (the `tree` above), nothing overlaid, recorded at 0cee5f603.

## Break

the freeze-unreadable alarm no longer sums the board's and the broker's DeploymentFreezeUnreadable, so their failed freeze reads raise no alarm

```diff
diff --git a/voc-datalake/lib/stacks/dlq-alarms.ts b/voc-datalake/lib/stacks/dlq-alarms.ts
--- a/voc-datalake/lib/stacks/dlq-alarms.ts
+++ b/voc-datalake/lib/stacks/dlq-alarms.ts
@@ -270,7 +270,7 @@
  *  engineering agents, their two function URLs'. */
 function deploymentFreezeServices(enabledPlugins: PluginManifest[], engineering: boolean): string[] {
   const webhooks = enabledPlugins.filter((p) => p.infrastructure.webhook?.enabled).map((p) => `voc-webhook-${p.id}`);
-  return [...DEPLOYMENT_FREEZE_API_SERVICES, ...webhooks, ...(engineering ? ENGINEERING_FREEZE_SERVICES : [])];
+  return [...DEPLOYMENT_FREEZE_API_SERVICES, ...webhooks]; // voc-eval break
 }
 
 /**
```

## Red

```
   → expected [] to strictly equal [ 'voc-engineering-board', …(1) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on
AssertionError: expected [] to strictly equal [ 'voc-engineering-board', …(1) ]
- Expected
+ Received
    379|       .toStrictEqual(['voc-engineering-board', 'voc-engineering-broker…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on 10ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

```
✓ lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on 10ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

```
✓ lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on 10ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

## Reasons

- **Tests the item.** Sums the board's and the broker's failed freeze reads only when the engineering agents are on.
- **Real path.** calls the real opsAlertsWiring on a probe stack with and without -c engineeringAgents=true and reads OPS_ALERTS_FREEZE_SERVICES; no stand-in
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the freeze-unreadable alarm no longer sums the board's and the broker's DeploymentFreezeUnreadable, so their failed freeze reads raise no alarm), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree d96f0bc4 at 2245904fa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 2245904fa as 7.578.00, taken for voc-eval/248 (voc-lead's 12:38 split, which gave voc-eval2 the moved digests in 7.597.00's and 7.598.00's files): a later carry edited this test's file or its chain, which moved its digest.
