---
item: 7.490.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
digest: 9ca7b54bf653ef1c72e471f4baea32917bb74b42eaf732bef3f781f5782e8593
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

3h-M3: a rerun of a delta pass keeps what its earlier attempts recorded putting.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
```

## Break

(Refitted to the code as it is now, the same rule: An earlier attempt's puts are forgotten: put_before keeps each family a pass's record named but drops the digests of its targets and done digests, so a rerun's row no longer names the tokens its first attempt put.) 7.490.00's fix reverted: its change to `voc-datalake/scripts/workspaces/migrate_copy.py` (commit bb5bbf586) applied in reverse, every hunk, so a rerun of a delta pass records only its own attempt's puts again. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 81c410e7d..6bc87a36b 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -936,7 +936,7 @@ def put_before(row: Mapping[str, Any], *, single: str | None) -> dict[str, list[
                                   for family, digests in (row.get(PUT_BEFORE) or {}).items()}
     for name in ('targets', 'digests'):
         for family, digest in (row.get(name) or {}).items():
-            found.setdefault(str(family), set()).add(str(digest))
+            found.setdefault(str(family), set())  # voc-eval3 break
     _add_one_digest(found, row, single)
     return {family: sorted(digests) for family, digests in sorted(found.items())}
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put ___
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:525: in test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
    assert _digest(script, tokens_copied, first) in row['put_before']['design-tools']
E   AssertionError: assert '2b0b12445a6c5c398f7b965d3ef91c2ec5df75ea7cfbdc21d8905af0392de816' in []
E    +  where '2b0b12445a6c5c398f7b965d3ef91c2ec5df75ea7cfbdc21d8905af0392de816' = _digest(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfe8e4d7f4ca0>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xfe8e4dea5940>), {'figma_token': 'example-figma-token-4567', 'github_token': 'example-github-token'})
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,620+0000","service":"test-shared","workspace_id":"ws_01M9JFJY38ZPA62RNSMM4QMZ3Y"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
============================== 1 failed in 1.26s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.26s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.22s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.22s ===============================
```

## Reasons

7.487.00's carry review: the first attempt puts tokens A and stops before its done record; the same freeze's rerun for tokens B writes its pending row, then its put fails. Default holds A, which the row still names (``put_before``), so a later freeze puts its tokens over A, never taking A for another writer's. Real path: M3's delta pass (scripts/workspaces/migrate_copy.py's plugins, design-tools and radar-exa steps) over moto's tables and secrets through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: red with the fix reverted (its own change, every hunk); its breaks written here.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00 (the mirror) rewrote the code around the Break; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
