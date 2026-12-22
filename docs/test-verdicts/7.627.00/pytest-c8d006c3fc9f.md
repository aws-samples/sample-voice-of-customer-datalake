---
item: 7.627.00
test: voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheDocument::test_its_title_names_the_persona_and_no_date_the_card_shows_it
digest: 194b170f43f0e5f99b786705da4d9a0af94055d1f32fb896c3739b45e8d8bcfb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheDocument::test_its_title_names_the_persona_and_no_date_the_card_shows_it
```



## Break

The interview document's title carries the session's start date again, as before 7.627.00.

```diff
diff --git a/voc-datalake/lambda/shared/voice_transcripts.py b/voc-datalake/lambda/shared/voice_transcripts.py
--- a/voc-datalake/lambda/shared/voice_transcripts.py
+++ b/voc-datalake/lambda/shared/voice_transcripts.py
@@ -248,7 +248,7 @@
             'document_type': PERSONA_INTERVIEW_TYPE, 'synthetic': True,
             # (7.627.00) No date in the title: the document card's row shows the date already, and the ordinal tells
             # one persona's interviews apart.
-            'title': f'Interview with {persona_name or "a persona"}'[:200],
+            'title': f'Interview with {persona_name or "a persona"}'[:200] + f' ({str(row.get("connected_at") or row.get("created_at") or "")[:10]})',
             'content': content_markdown(persona_name, turns, summary, quotes),
             'derivation': {
                 'kind': PERSONA_INTERVIEW_TYPE, 'persona_ids': [str(row['persona_id'])],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py F              [100%]
voc-datalake/lambda/shared/test/test_voice_transcripts.py:96: in test_its_title_names_the_persona_and_no_date_the_card_shows_it
E   AssertionError: assert 'Interview wi... (2026-11-21)' == 'Interview with Maria'
E     
E     - Interview with Maria
E     + Interview with Maria (2026-11-21)
E     ?                     +++++++++++++
FAILED voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheDocument::test_its_title_names_the_persona_and_no_date_the_card_shows_it
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `voice_transcripts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

## Reasons

- **Tests the item.** Its title names the persona and no date the card shows it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the interview document's title carries the session's start date again, as before 7.627.00), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-g's item 7, the owner's: no date in an interview's title; voc-lead 12-21 22:23) at 30e8fe5f7 with 7.627.00's working tree.
