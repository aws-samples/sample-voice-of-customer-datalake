---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py::test_the_freeze_row_holds_none_of_the_merged_statements_names_but_its_keys
digest: 7b9fb18eb13c810d1919499e8ea7e4a6c3e06b575eb6aa528d7c37e286eebefe
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py::test_the_freeze_row_holds_none_of_the_merged_statements_names_but_its_keys
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the freeze row's key carries a status attribute, one of the resolver's names the merged read statement allows

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -44,7 +44,7 @@
 
 #: The freeze row's partition in voc-workspaces (a control-plane row, never a workspace's ``WS#…``).
 FREEZE_PARTITION: Final = 'MIGRATION#freeze'
-FREEZE_KEY: Final = {'pk': FREEZE_PARTITION, 'sk': 'freeze'}
+FREEZE_KEY: Final = {'pk': FREEZE_PARTITION, 'sk': 'freeze', 'status': 'frozen'}  # voc-eval break
 #: What a reader reads of the row: its keys alone (its presence is the freeze).
 FREEZE_READ_ATTRIBUTES: Final = ('pk', 'sk')
 #: The freeze row's hold (7.533.00): its end and its start, written by M3's ``run --hold`` (its one home: the script
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py F         [100%]
voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py:72: in test_the_freeze_row_holds_none_of_the_merged_statements_names_but_its_keys
E   AssertionError: assert {'status'} == set()
E     
E     Extra items in the left set:
E     'status'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py::test_the_freeze_row_holds_none_of_the_merged_statements_names_but_its_keys
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_freeze_rows_attributes.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The freeze row holds none of the merged statements names but its keys.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the freeze row's key carries a status attribute, one of the resolver's names the merged read statement allows), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
