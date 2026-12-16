---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_any_other_object_is_copied_byte_for_byte[ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl]
digest: 1fff81652cd8b7c75e4e19c460430b5fe32a3051220a98c47873e7963c6387eb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, E2, rebuilt on the current object copy: M2's engineering-objects step copies the engineering workspace bucket's ws/default/… objects to default's ws/{d}/… in the same bucket.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_any_other_object_is_copied_byte_for_byte[ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

Every object's body is taken as one the rules read, so the walk reads a transcript or a patch whole instead of streaming it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_engineering_objects.py b/voc-datalake/scripts/workspaces/migration_engineering_objects.py
--- a/voc-datalake/scripts/workspaces/migration_engineering_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_engineering_objects.py
@@ -66,7 +66,7 @@
 def rewritten(key: str) -> bool:
     """Whether the object at ``key`` is one whose body the rules read (a ``.json`` object): every other object is
     copied as it is, streamed, never read whole."""
-    return key.endswith(JSON_SUFFIX)
+    return key.endswith((JSON_SUFFIX, '.jsonl', '.md', '.diff'))  # voc-eval break
 
 
 def _form_of(text: str, parsed: Any) -> Mapping[str, Any] | None:
@@ -85,7 +85,7 @@
     """The object's body as default holds it: a ``.json`` object's references re-keyed by ``rescoped`` (and a
     report's scope field), in the form its writer wrote; any other object, and a JSON one with nothing to re-key, as
     it is. ObjectRefused (``unknown_json_form``) for a body that would change and is in none of the writers' forms."""
-    if not rewritten(key):
+    if not key.endswith(JSON_SUFFIX):
         return body
     try:
         text = body.decode('utf-8')
```

## Red

```
_ test_any_other_object_is_copied_byte_for_byte[ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py:113: in test_any_other_object_is_copied_byte_for_byte
    assert not script.eng_objects.rewritten(key)  # and the walk streams it, never reading it whole
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert not True
E    +  where True = <function rewritten at 0xf3816d772770>('ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl')
E    +    where <function rewritten at 0xf3816d772770> = <module 'migration_engineering_objects' from '<scratch>/voc-datalake/scripts/workspaces/migration_engineering_objects.py'>.rewritten
E    +      where <module 'migration_engineering_objects' from '<scratch>/voc-datalake/scripts/workspaces/migration_engineering_objects.py'> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.eng_objects
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_any_other_object_is_copied_byte_for_byte[ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl]
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_any_other_object_is_copied_byte_for_byte[ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl]
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

- **Tests the item.** Any other object is copied byte for byte.
- **Real path.** The real operator step (`migrate_copy.py`'s engineering objects plan) and its engine (`migration_engineering_objects.py`, `migration_objects.py`), loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every object's body is taken as one the rules read, so the walk reads a transcript or a patch whole), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.415.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (2 hunks). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
