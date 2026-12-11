---
item: 7.382.00
test: voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_a_workspaces_plan_is_counted_kept_with_the_others
digest: f0152098c29587ef39e7f8bd87922ed810aff51739f807550e6bbba939b4a623
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1, the migration's dry run: the six row forms M1 found unplaced on a deployment each get a family, their kind decided by their writers, so M1's families_placed check passes on them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_a_workspaces_plan_is_counted_kept_with_the_others
```

## Break

In `scripts/workspaces/migration_families.py`, `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]` made `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk) and form.family != 'plans']`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -426,7 +426,7 @@
     a workspace id too: a row its readers refuse, never the deployment's)."""
     if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):
         return None
-    matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]
+    matches = [form for form in FORMS if form.table == table and form.matches(pk, sk) and form.family != 'plans']
     if not matches:
         return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
     form = max(matches, key=Form.specificity)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_placed.py F      [100%]
voc-datalake/lambda/shared/test/test_migration_families_placed.py:51: in test_a_workspaces_plan_is_counted_kept_with_the_others
E   AssertionError: assert ('unplaced', ...laced', False) == ('plans', 'kept', True)
E     
E     At index 0 diff: 'unplaced' != 'plans'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_a_workspaces_plan_is_counted_kept_with_the_others
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_placed.py .      [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_placed.py .      [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_placed.py .      [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: Its META names the workspace, its steps and events do not (shared/plans_store.py): every row of a plan is counted alike, kept where it is, never copied. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migration_families.py`, `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]` made `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk) and form.family != 'plans']`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.382.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.382.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.382.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.382.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.382.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
