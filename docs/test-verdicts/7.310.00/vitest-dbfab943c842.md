---
item: 7.310.00
test: voc-datalake/lib/stacks/retention-defaults-seed.test.ts::a born deployment's platform retention defaults (3h-S12a: written, never inferred) > runs the Python handler inline, within the inline ceiling, given the switch it reads
digest: d5af53567594099be7cab9df4163dc30a3fda821d11460363709888bcc57bd74
verdict: ACCEPT
evaluator: voc-eval/227
author: voc-mp-e/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), with vitest. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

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
     × runs the Python handler inline, within the inline ceiling, given the switch it reads 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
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
+ MOVE = 'scripts/retention/move_windows.py'
+ _REQUIRED = ('TableName', 'Release')
+ PHYSICAL_ID = 'voc-retention-defaults-born'
+ def handler(event, _context):
+     return seed(event, boto3.client('cloudformation'), boto3.client('dynamodb'), os.environ)
+ def seed(event, cloudformation, dynamodb, env):
+     if event.get('RequestType') != 'Create':
+         return _answer('skipped')
+     props = event.get('ResourceProperties', {})
+     if missing := [name for name in _REQUIRED if not props.get(name)]:
+         raise ValueError(f'{", ".join(_REQUIRED)} are required (missing {", ".join(missing)})')
+     if env.get(SWITCH[0]) != SWITCH[1]:
```

The failure is the test's own expectation, shown above.

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical to the staged file:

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
