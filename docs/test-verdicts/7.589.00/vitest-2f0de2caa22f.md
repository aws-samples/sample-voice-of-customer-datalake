---
item: 7.589.00
test: voc-datalake/lib/stacks/retention-engineering-actors.test.ts::the engineering runs' actors (7.499.00) > reads the runs list and a run's rows for their keys, its status and who acted, nothing else
digest: 2f59e8fddd71f8fc40f4c932f2b400b4bb2ed5c81baeb43db4f144d9d5333d12
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-engineering-actors.test.ts -t '^the engineering runs'"'"' actors \(7\.499\.00\) > reads the runs list and a run'"'"'s rows for their keys, its status and who acted, nothing else$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The actors Query's dynamodb:Attributes list drops 'feedback' (7.606.00's cited review ids).

```diff
diff --git a/voc-datalake/lib/stacks/retention-engineering-actors.ts b/voc-datalake/lib/stacks/retention-engineering-actors.ts
--- a/voc-datalake/lib/stacks/retention-engineering-actors.ts
+++ b/voc-datalake/lib/stacks/retention-engineering-actors.ts
@@ -19,7 +19,7 @@
 /** What it reads: those, META's `status` (a run under way is only read) and (7.589.00) META's `feedback`, its cited
  *  review ids (a run that cites the person's erased reviews is reached: engineering_citations.py). */
 const ENGINEERING_ACTOR_READ_ATTRIBUTES = ['pk', 'sk', 'status', 'started_by', 'stop_requested_by', 'parent', 'actor',
-  'posted_by', 'updated_by', 'lease_agent', 'by', 'feedback'];
+  'posted_by', 'updated_by', 'lease_agent', 'by'];  // voc-eval break
 
 /**
  * The walk's two statements on voc-engineering, both on `partitions` (the runs lists' and the runs' partitions of every
```

## Red

```
     × reads the runs list and a run's rows for their keys, its status and who acted, nothing else 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/retention-engineering-actors.test.ts > the engineering runs' actors (7.499.00) > reads the runs list and a run's rows for their keys, its status and who acted, nothing else
AssertionError: expected [ { …(3) } ] to strictly equal [ { …(3) } ]
- Expected
+ Received
-         "feedback",
 ❯ lib/stacks/retention-engineering-actors.test.ts:41:47
```

The failure is the test's own expectation, shown above.

## Green

After `retention-engineering-actors.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/retention-engineering-actors.test.ts > the engineering runs' actors (7.499.00) > reads the runs list and a run's rows for their keys, its status and who acted, nothing else 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/retention-engineering-actors.test.ts > the engineering runs' actors (7.499.00) > reads the runs list and a run's rows for their keys, its status and who acted, nothing else 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/retention-engineering-actors.test.ts > the engineering runs' actors (7.499.00) > reads the runs list and a run's rows for their keys, its status and who acted, nothing else 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Reads the runs list and a run's rows for their keys, its status and who acted, nothing else.
- **Real path.** A real slip: the grant would no longer cover META's feedback, so the walk's projection of it would be denied in production.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the actors Query's dynamodb:Attributes list drops 'feedback' (7.606.00's cited review ids)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
