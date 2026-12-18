---
item: 7.310.00
test: voc-datalake/lib/stacks/retention-defaults-seed.test.ts::a born deployment's platform retention defaults (3h-S12a: written, never inferred) > runs the Python handler inline, within the inline ceiling, given the switch it reads
digest: 4bc77c59226c4fa8a23b9532303ffe3ebb5b5cbd6a68882bcfbd40d418fb55a6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

M0c's born row: a deployment born on workspaces gets its platform retention row, empty and stripped, at its core stack's creation, written once by an inline custom resource held to its own reads and the row's put; never on an existing stack, an older table, a profile holding a window, or over a row already there; the readers then answer no window.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-defaults-seed.test.ts -t '^a born deployment'"'"'s platform retention defaults \(3h-S12a: written, never inferred\) > runs the Python handler inline, within the inline ceiling, given the switch it reads$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The handler reads the switch's value as `True`, not the deployment's `true`.

```diff
diff --git a/voc-datalake/lambda/custom_resources/retention_defaults_born.py b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
--- a/voc-datalake/lambda/custom_resources/retention_defaults_born.py
+++ b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
@@ -19,7 +19,7 @@
 PROFILES_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
 WINDOW_FIELDS = ('retention_days', 'retention_legal_basis')
 STATE = 'stripped'
-SWITCH = ('PROJECTS_RESOLVE', 'true')
+SWITCH = ('PROJECTS_RESOLVE', 'True')
 MOVE = 'scripts/retention/move_windows.py'
 _REQUIRED = ('TableName', 'Release')
 
```

## Red

```
 ❯ lib/stacks/retention-defaults-seed.test.ts (9 tests | 1 failed | 8 skipped) 890ms
   ❯ a born deployment's platform retention defaults (3h-S12a: written, never inferred) (9)
     × runs the Python handler inline, within the inline ceiling, given the switch it reads 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > runs the Python handler inline, within the inline ceiling, given the switch it reads
AssertionError: expected '"""A born deployment\'s platform rete…' to contain 'SWITCH = (\'PROJECTS_RESOLVE\', \'tru…'
- Expected
+ Received
- SWITCH = ('PROJECTS_RESOLVE', 'true')
+ """A born deployment's platform retention row (3h-S12a; lib/stacks/retention-defaults-seed.ts).
+ On Create, with the switch on, while its own stack is CREATE_IN_PROGRESS on a table no older than it, and when no
+ source profile holds a window: PLATFORM#retention, empty and stripped, never over a row already there. Else nothing
+ (the windows move with MOVE). Update and Delete do nothing; a failed read raises.
+ """
+ import logging
+ import os
+ from datetime import UTC, datetime
+ import boto3
+ from boto3.dynamodb.types import TypeDeserializer
+ logger = logging.getLogger()
+ logger.setLevel(logging.INFO)
+ #: A test holds each to shared/'s.
+ ROW_KEY = {'pk': 'PLATFORM#retention', 'sk': 'config'}
+ PROFILES_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
+ WINDOW_FIELDS = ('retention_days', 'retention_legal_basis')
+ STATE = 'stripped'
+ SWITCH = ('PROJECTS_RESOLVE', 'True')
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > runs the Python handler inline, within the inline ceiling, given the switch it reads 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > runs the Python handler inline, within the inline ceiling, given the switch it reads 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/retention-defaults-seed.test.ts > a born deployment's platform retention defaults (3h-S12a: written, never inferred) > runs the Python handler inline, within the inline ceiling, given the switch it reads 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** Runs the Python handler inline, within the inline ceiling, given the switch it reads.
- **Real path.** VocCoreStack synthesized by the suite's core-stack fixture with the switch's prop, read as CloudFormation; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the handler reads the switch's value as `True`, not the deployment's `true`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: the train's stack edits (7.326.00's deployed record among them) changed a test helper this file imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written, the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.310.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
