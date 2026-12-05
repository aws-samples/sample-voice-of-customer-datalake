---
item: 7.327.00
test: voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py::test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
digest: ed10c63064cea29ddca55b83bb8d8a2f4d5bec7089f59f6e4393354b74027696
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure by email removes the address from the asks its holder sent (7.287.00's follow-up): the deployment's erasure job walks the asks' listing a page a step, records each ask it clears (never the address) and removes the sender's address only while the ask still holds it; an ask still sending sends its later emails without a Reply-To; the erasure panel counts the asks cleared.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py::test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
```

## Break

The send job uses the ask as read at its start, not as each send's own read finds it: `_send_one(table, current, …)` made `_send_one(table, ask, …)` in `shared/participants_send.py`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
index 4b695ab04..202e08224 100644
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -204,7 +204,7 @@ def _send_batch(table: Any, ask: Mapping[str, Any], rows: list[dict[str, Any]],
                 return ASK_CANCELLED
             # (the ask as read at the start, with its sender's address as it is now: absent once erased)
             current = {**{name: value for name, value in ask.items() if name != SENDER_EMAIL_FIELD}, **(state or {})}
-            _send_one(table, current, row, people.get(str(row['person_id'])), settings, pacer)
+            _send_one(table, ask, row, people.get(str(row['person_id'])), settings, pacer)
         last = str(row['sk'])
     return None
 
```

## Red

The test file run on this break (1 of 2 red, this one); this test's section, red at its own assertion:

```
_ test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed _
voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py:50: in test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
    assert _reply_tos(world) == [['ada@example.com'], None, None]
E   AssertionError: assert [['ada@exampl...example.com']] == [['ada@exampl...], None, None]
E     
E     At index 1 diff: ['ada@example.com'] != None
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py::test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed
========================= 1 failed, 1 passed in 0.85s ==========================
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

voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py .   [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py .   [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_ask_sender_erasure.py .   [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

An ask still sending when its sender's address is erased sends its later emails without a Reply-To: the real send job, the email client faked at its edge, reads the ask before each send. Red when it uses the ask as read at its start (the erased address is still the Reply-To).
