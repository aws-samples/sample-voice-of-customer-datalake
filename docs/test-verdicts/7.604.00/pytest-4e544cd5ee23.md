---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_a_message_queued_after_a_persons_erasure_request_is_refused
digest: dfdff8b49912479d0755c88c5daf2186c4e0adf94d2d7ff870bce05900da09ba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's (d) (12-15 18:05 "yes to (d)"; 18:21 "(2) yes: refuse messages queued before the erasure; after it, refuse only for a person's or item's erasure request, not a whole-source erase or reten…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_a_message_queued_after_a_persons_erasure_request_is_refused
```



## Break

After the removal only an unknown kind refuses: a person's erasure request lets the message through.

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -130,5 +130,5 @@
         own = tombstone.get('kind')
         return Judgement(tombstone=True, refused=Refusal(str(own) if own in KINDS else None, at))
     kind = _kind(tombstone, read)
-    return Judgement(tombstone=True, refused=Refusal(kind, at) if kind in (None, KIND_REQUEST) else None)
+    return Judgement(tombstone=True, refused=Refusal(kind, at) if kind is None else None)  # voc-eval break
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:53: in test_a_message_queued_after_a_persons_erasure_request_is_refused
E   AssertionError: assert None == Refusal(kind='request', deleted_at='2026-12-15T12:00:00+00:00')
E    +  where None = refusal(<shared.test.test_erased_items.Rows object at 0xf96777679fd0>, 'web', 'f1', None, datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc))
E    +    where <shared.test.test_erased_items.Rows object at 0xf96777679fd0> = Rows({'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase', 'deleted_at': '2026-12-15T12:00:00+00:00', ...})
E    +      where {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase', 'deleted_at': '2026-12-15T12:00:00+00:00', ...} = _tombstone(kind='request')
E    +  and   Refusal(kind='request', deleted_at='2026-12-15T12:00:00+00:00') = Refusal('request', '2026-12-15T12:00:00+00:00')
E    +    where '2026-12-15T12:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xf967791e79f0>()
E    +      where <built-in method isoformat of datetime.datetime object at 0xf967791e79f0> = datetime.datetime(2026, 12, 15, 12, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_a_message_queued_after_a_persons_erasure_request_is_refused
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **Tests the item.** A message queued after a persons erasure request is refused.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (after the removal only an unknown kind refuses: a person's erasure request lets the message through), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
