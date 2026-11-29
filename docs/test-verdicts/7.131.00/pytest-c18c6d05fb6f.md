---
item: 7.131.00
test: voc-datalake/lambda/shared/test/test_cancellation_code_readers.py::test_no_production_module_spells_a_cancellation_code_of_its_own
digest: dff34397d4863bf90222ddf726494bd94c85ec52e79da190b1be7c6084d31005
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: a7c576ec6
tree: 05f1664b72dfe40ba049669bb643682361973293
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The two per-entry codes of a cancelled DynamoDB transaction (`ConditionalCheckFailed`, `TransactionConflict`) have
one home, `shared/aws.py`. Every production reader under `lambda/`, `plugins/` and `scripts/` takes them from there
instead of spelling them again, so none can drift unseen. No behaviour changes: the four readers decide as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_cancellation_code_readers.py::test_no_production_module_spells_a_cancellation_code_of_its_own
```

The command was run on a scratch tree: a7c576ec6 plus the change's six staged code and test files
(`lambda/jobs/retention/boards_rekey.py`, `lambda/shared/aws.py`, the test, `plugins/_shared/base_ingestor.py`, and
`scripts/projects/backfill_review_registries.py` and `switch_projects.py`), each checked byte-equal with `cmp`.
`-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

One reader spells its own code again (the state the release removes), in the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -89,7 +89,7 @@
     if not {str(reason.get('Code') or 'None') for reason in reasons} <= _RETRIED:
         raise error
     old = reasons[_OLD_ROW] if len(reasons) > _OLD_ROW else {}
-    if old.get('Code') == CONDITION_FAILED and not old.get('Item'):
+    if old.get('Code') == 'ConditionalCheckFailed' and not old.get('Item'):
         return SUPPORT_GONE
     return SUPPORT_CHANGED
```

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
_______ test_no_production_module_spells_a_cancellation_code_of_its_own ________
<scratch>/voc-datalake/lambda/shared/test/test_cancellation_code_readers.py:53: in test_no_production_module_spells_a_cancellation_code_of_its_own
E   AssertionError: assert ['lambda/jobs..._rekey.py:92'] == []
E     
E     Left contains one more item: 'lambda/jobs/retention/boards_rekey.py:92'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_cancellation_code_readers.py::test_no_production_module_spells_a_cancellation_code_of_its_own
============================== 1 failed in 3.27s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_cancellation_code_readers.py::test_no_production_module_spells_a_cancellation_code_of_its_own
============================== 1 passed in 2.02s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_cancellation_code_readers.py::test_no_production_module_spells_a_cancellation_code_of_its_own
============================== 1 passed in 2.02s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_cancellation_code_readers.py::test_no_production_module_spells_a_cancellation_code_of_its_own
============================== 1 passed in 2.04s ===============================
```

## Reasons

- **tests_item**: the item is a plumbing invariant: the codes' one home. The test asserts exactly that, over the
  production source itself. It must find no string constant equal to either code outside `shared/aws.py`, and the
  failure names the file and line. It also refuses to pass on an empty or missing scan: each of the three roots must
  hold more than ten production files, and the home must still define both codes.
- **real_path**: it parses the real production modules (an AST walk over `lambda/`, `plugins/` and `scripts/`), with
  no fakes. Tests and build outputs are left out, which is the release's own rule.
- **fails_on_break**: putting one literal back in a production reader turns it red at its own assertion, naming
  `lambda/jobs/retention/boards_rekey.py:92`.
- **not_tautology**: the expected value is the empty list and the codes are the test's own literals. Nothing comes
  from the module under test except the home's count of two, which is a guard, not the assertion that proves the
  item.
- **stable_3x**: three green runs, 1 passed each. It is a static scan, with no clock and no sleep.
- **runs_in_gate**: a module-level `test_` function in `shared/test/` under the testpaths, with no skip mark. The
  brief resolves it.
