---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_label_of_names_an_item_only_for_a_key_that_holds_its_id[silver-source0-None]
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_label_of_names_an_item_only_for_a_key_that_holds_its_id[silver-source0-None]'
```



## Break

A Silver key's platform segment is no longer held to the plain-name rule.

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -77,7 +77,7 @@
     parts = source.split('/')
     if family == 'silver' and len(parts) >= _SILVER_PARTS and source.startswith(SILVER_PREFIX):
         platform, feedback_id = parts[1], parts[2]
-        return (platform, feedback_id) if _PLAIN.match(platform) and _PLAIN.match(feedback_id) else None
+        return (platform, feedback_id) if _PLAIN.match(feedback_id) else None  # voc-eval break
     if family == 'raw' and source.startswith(LABELLED['raw']):
         archive = parse_item_key(source)
         platform = parts[1]
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:341: in test_label_of_names_an_item_only_for_a_key_that_holds_its_id
E   AssertionError: assert ('h.dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa') == None
E    +  where ('h.dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa') = <function label_of at 0xf6b2d0865900>('silver', 'silver/h.dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/0123456789abcdef.json')
E    +    where <function label_of at 0xf6b2d0865900> = gone_labels.label_of
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_label_of_names_an_item_only_for_a_key_that_holds_its_id[silver-source0-None]
========================= 1 failed, 1 warning in 0.15s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

## Reasons

- **Tests the item.** Label of names an item only for a key that holds its id.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a Silver key's platform segment is no longer held to the plain-name rule), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). This case's break is the plain-name rule of its own platform segment, the rule this case pins (its function was pre-judged GO at 40167f218 on another case).
