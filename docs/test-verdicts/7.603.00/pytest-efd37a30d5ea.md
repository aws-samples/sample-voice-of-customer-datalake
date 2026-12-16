---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_once_for_both_rules
digest: 575fff54a97fa9288d113bd46b2a9fa6558d88788bc68796ce0e16034dc4c92d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_once_for_both_rules
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

the copy's versions are read again for each rule

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -196,7 +196,7 @@
     whole: list[Sequence[SourceRun]] = []
 
     def copied(key: str) -> datetime | None:
-        if key not in newest:
+        if True:  # voc-eval break
             newest[key] = newest_version(versions(key))
         return newest[key]
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py F                    [100%]
voc-datalake/lambda/shared/test/test_gone_labels.py:300: in test_the_copys_versions_are_read_once_for_both_rules
E   AssertionError: assert ['raw/web/202...9abcdef.json'] == ['raw/web/202...9abcdef.json']
E     
E     Left contains one more item: 'raw/web/2026/01/01/msg_1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_copys_versions_are_read_once_for_both_rules
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The copys versions are read once for both rules.
- **Real path.** Drives shared/gone_labels.py's real label and its readers, the tombstones and the runs injected or on moto's DynamoDB, the versions as S3 lists them.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the copy's versions are read again for each rule), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
