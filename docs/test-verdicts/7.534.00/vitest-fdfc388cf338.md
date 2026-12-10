---
item: 7.534.00
test: voc-datalake/lib/stacks/retention-hold-alarm.test.ts::M3's hold alarm > names the worker, the role and the group as the operator's script finds them
digest: 6574eee413f7bdf51a177c845c9949e71aa46f096f8f139560691c33162570d7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: the alarm at the hold's end (the design's step 6; decided 2026-12-10). `run --hold` puts one one-time EventBridge Scheduler entry at the hold's end; voc-retention's check raises an alarm only if the hold still stands then. It costs nothing unless a hold outlives its end: then one invocation. The cut-over's `run --apply` and `resume --apply` stay refused.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-hold-alarm.test.ts -t '^M3'"'"'s hold alarm > names the worker, the role and the group as the operator'"'"'s script finds them$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at b00a9ee68 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/lib/stacks/retention-hold-alarm.ts`, `new iam.Role(scope, 'MigrationHoldSchedulerRole', {` became `new iam.Role(scope, 'MigrationHoldRole', {`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lib/stacks/retention-hold-alarm.ts b/voc-datalake/lib/stacks/retention-hold-alarm.ts
index 05d8a5882..32a542dae 100644
--- a/voc-datalake/lib/stacks/retention-hold-alarm.ts
+++ b/voc-datalake/lib/stacks/retention-hold-alarm.ts
@@ -36,7 +36,7 @@ export function createHoldAlarmSchedules(scope: Construct, uniqueName: (baseName
   const retentionArn = stack.formatArn({
     service: 'lambda', resource: 'function', resourceName: functionName, arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME,
   });
-  const role = new iam.Role(scope, 'MigrationHoldSchedulerRole', {
+  const role = new iam.Role(scope, 'MigrationHoldRole', {
     description: "EventBridge Scheduler's role for M3's hold alarm: invokes the retention worker only",
     assumedBy: new iam.ServicePrincipal('scheduler.amazonaws.com', {
       conditions: { StringEquals: { 'aws:SourceAccount': stack.account }, ArnEquals: { 'aws:SourceArn': groupArn } },
```

## Red

```
 × lib/stacks/retention-hold-alarm.test.ts > M3's hold alarm > names the worker, the role and the group as the operator's script finds them 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  lib/stacks/retention-hold-alarm.test.ts > M3's hold alarm > names the worker, the role and the group as the operator's script finds them
AssertionError: expected [] to have a length of 1 but got +0
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ lib/stacks/retention-hold-alarm.test.ts > M3's hold alarm > names the worker, the role and the group as the operator's script finds them 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/retention-hold-alarm.test.ts > M3's hold alarm > names the worker, the role and the group as the operator's script finds them 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/retention-hold-alarm.test.ts > M3's hold alarm > names the worker, the role and the group as the operator's script finds them 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

The worker, the role and the group carry the logical names the operator's script finds them by. Real path: the whole CDK app synthesized, the role's and the group's resources read from the template; nothing mocked. Not a tautology: the expected names and statements are the test's own literals. Red on this break at its own assertion; green 3/3 after the restore. Its breaks written here, at the freeze (no pre-judge).
