---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Settings/AlertsCard.test.tsx::AlertsCard: the alarm set short of what alerting makes > says nothing with every alarm there, or with alerting off
digest: 794742edee11bf8512f3292649aadc19e6c7eb2b8fb95e97a1a96e99f3495e39
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/AlertsCard.test.tsx -t '^AlertsCard: the alarm set short of what alerting makes > says nothing with every alarm there, or with alerting off$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The alarms-short line shows even with alerting off. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/AlertsCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/AlertsCard.tsx
@@ -134,1 +134,1 @@
-  if (!status.enabled || status.alarms.length >= status.expected_alarm_count) return null
+  if (status.alarms.length >= status.expected_alarm_count) return null
```

## Red

```
 ❯ src/pages/Settings/AlertsCard.test.tsx (16 tests | 1 failed | 15 skipped) 137ms
   ❯ AlertsCard: the alarm set short of what alerting makes (3)
     × says nothing with every alarm there, or with alerting off 135ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/AlertsCard.test.tsx > AlertsCard: the alarm set short of what alerting makes > says nothing with every alarm there, or with alerting off
AssertionError: expected <p class="text-xs text-warn"></p> to be null
- Expected:
+ Received:
 ❯ src/pages/Settings/AlertsCard.test.tsx:179:53
    179|     expect(screen.queryByText(/alarms are set up/)).toBeNull()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/AlertsCard.test.tsx > AlertsCard: the alarm set short of what alerting makes > says nothing with every alarm there, or with alerting off 124ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/pages/Settings/AlertsCard.test.tsx > AlertsCard: the alarm set short of what alerting makes > says nothing with every alarm there, or with alerting off 125ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/pages/Settings/AlertsCard.test.tsx > AlertsCard: the alarm set short of what alerting makes > says nothing with every alarm there, or with alerting off 131ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (the alarms-short line shows even with alerting off).
- **real_path**: it drives the product's own code (AlertsCard.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
