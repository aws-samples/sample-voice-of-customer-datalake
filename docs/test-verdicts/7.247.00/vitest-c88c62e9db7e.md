---
item: 7.247.00
test: voc-datalake/lambda/stream/src/plan-step/think-tools.test.ts::think steps > never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack
digest: 1a3480e478f64b8aabe81f64105f88e57262b185ee514e76207ec0b277c062b0
verdict: ACCEPT
evaluator: voc-eval/158
author: voc-mp-c/author
sha: 3d986600e
tree: 5f8172c29d731e59ce9ba6abb29ef51fadebd4b4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

On the chat page the assistant can see what is set up and what is running: list_scrapers, get_scraper_status, list_review_site_methods, and for administrators get_source_run, list_source_runs and list_import_runs, each read in the caller's verified workspace scope and refused before any call for a scope that was not verified; no setup write; one guidance line naming only the reads the caller has; think steps never offered list_import_runs; the manual import API read only for its history; the recall sends the caller's workspace.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/think-tools.test.ts -t '^think steps > never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

Think steps may offer list_import_runs.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/think.ts b/voc-datalake/lambda/stream/src/plan-step/think.ts
--- a/voc-datalake/lambda/stream/src/plan-step/think.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/think.ts
@@ -25,7 +25,7 @@
 // MANUAL_IMPORT_FUNCTION).
 const THINK_EXCLUDED_TOOLS: readonly string[] = [
   'web_search', 'get_plan', 'plan_catalogue', 'plan_lookup', 'list_users', 'get_user_access', 'get_radar',
-  'list_participant_lists', 'search_feature_requests', 'list_import_runs',
+  'list_participant_lists', 'search_feature_requests',
 ];
 const EXCLUDED: ReadonlySet<string> = new Set(THINK_EXCLUDED_TOOLS);
 const ADMIN_ONLY: ReadonlySet<string> = new Set(ADMIN_ONLY_SERVER_TOOLS);
```

## Red

```
     × never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/plan-step/think-tools.test.ts > think steps > never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack
AssertionError: expected [ 'search_feedback', …(17) ] to not include 'list_import_runs'
 ❯ src/plan-step/think-tools.test.ts:14:23
```

The failure is the test's own expectation, shown above.

## Green

After `think.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/think-tools.test.ts > think steps > never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/plan-step/think-tools.test.ts > think steps > never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/plan-step/think-tools.test.ts > think steps > never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (think steps may offer list_import_runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
