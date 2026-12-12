---
item: 7.578.00
test: voc-datalake/lib/stacks/dlq-alarms.test.ts::the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on
digest: 7dff857cf146c842770fd1916087de08c671665788101f0d9c0904532536d4b0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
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
     × sums the board's and the broker's failed freeze reads only when the engineering agents are on 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on
AssertionError: expected [] to strictly equal [ 'voc-engineering-board', …(1) ]
- Expected
+ Received
- [
-   "voc-engineering-board",
-   "voc-engineering-broker",
- ]
+ []
 ❯ lib/stacks/dlq-alarms.test.ts:354:8
```

The failure is the test's own expectation, shown above.

## Green

After `dlq-alarms.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
 ✓ lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
 ✓ lib/stacks/dlq-alarms.test.ts > the freeze alarm's engineering services (3g3-c, slice 2a; only with -c engineeringAgents=true) > sums the board's and the broker's failed freeze reads only when the engineering agents are on 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

## Reasons

- **Tests the item.** Sums the board's and the broker's failed freeze reads only when the engineering agents are on.
- **Real path.** calls the real opsAlertsWiring on a probe stack with and without -c engineeringAgents=true and reads OPS_ALERTS_FREEZE_SERVICES; no stand-in
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the freeze-unreadable alarm no longer sums the board's and the broker's DeploymentFreezeUnreadable, so their failed freeze reads raise no alarm), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
