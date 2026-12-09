---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
digest: 1cca9b7e2f1e64bbf2ee6e12c2697d2005bb479d4afdba85cdbf41a4842cb9a2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: M3's delta deletes an ask's copies its sender or an administrator deleted since M2 (voc-lead's 23:48, agreed with voc-mp-b at 02:31).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',; 'participant_asks'})` became `GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs'})  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3062,8 +3062,7 @@
 #: ``SENDCOUNT#`` rows (ttl, never copied) and ``TOKEN#`` rows (moved in place by M3, not copied) are not this
 #: family's. M3 stamps no ask's token for default before the delta yet; once it does, a delete here releases each
 #: recipient's stamped token first, as default's own ``delete_ask`` does (voc-mp-b's 02:31).
-GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
-                                 'participant_asks'})
+GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs'})  # voc-eval3 break
 #: The expiring families whose source expires on its ``ttl`` (shared/import_runs.py: a legacy run's 90 days): a gone
 #: source whose copy has no ``ttl`` is no expiry, so it stops M3 (counted ``{family}#no_ttl``).
 EXPIRES_BY_TTL: Final = frozenset({'import_runs'})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_persons_partition_left_with_nothing_has_its_index_row_dropped _____
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:245: in test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
    assert {f'ASK#{ASK_ID}', f'PERSON#{PERSON_ID}'}.isdisjoint(_index(walked))
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of set object at 0xed1ece7a2960>({'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'})
E    +    where <built-in method isdisjoint of set object at 0xed1ece7a2960> = {'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'}.isdisjoint
E    +    and   {'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'} = _index(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xed1ed1cc9d20>, meta=<function store_fo...'), 'voc-participants': dynamodb.Table(name='voc-participants')}, participants=dynamodb.Table(name='voc-participants')))

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
========================= 3 failed, 10 passed in 2.97s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.84s ===============================
```

## Reasons

Without the person's copy, the mirror was all of their partition in default: its index row goes too. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
