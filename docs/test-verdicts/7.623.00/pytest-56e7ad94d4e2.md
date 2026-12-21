---
item: 7.623.00
test: voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread
digest: b832da4f4d2ec4a92e70663fd8df60ae8768a1b5fc51b3225b34ce40fac4f986
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

When the check row is unread, an admin is not told why a pick falls back under the verdicts last read. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -631,1 +631,1 @@
-                           if entry is not None else UNREAD_WHY)  # (a status the check never writes: no readable verdict)
+                           if entry is not None else None)  # (a status the check never writes: no readable verdict)
```

## Red

```
_ test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread _
<scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py:277: in test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread
    assert _surface(payload, 'chat').get('fallback', {}).get('why') == settings_handler.UNREAD_WHY
E   AssertionError: assert None == 'The model check could not be read just now; the last reading this server made fails this model. Look again in a minute.'
E    +  where None = <built-in method get of dict object at 0xf7ab5f996700>('why')
E    +    where <built-in method get of dict object at 0xf7ab5f996700> = {'from': 'global.anthropic.claude-sonnet-5-5', 'to': 'global.anthropic.claude-sonnet-5', 'why': None}.get
E    +      where {'from': 'global.anthropic.claude-sonnet-5-5', 'to': 'global.anthropic.claude-sonnet-5', 'why': None} = <built-in method get of dict object at 0xf7ab5f996680>('fallback', {})
E    +        where <built-in method get of dict object at 0xf7ab5f996680> = {'key': 'chat', 'default_id': 'global.anthropic.claude-sonnet-5', 'default_usable': True, 'built_in_default': 'global.anthropic.claude-sonnet-5-5', ...}.get
E    +          where {'key': 'chat', 'default_id': 'global.anthropic.claude-sonnet-5', 'default_usable': True, 'built_in_default': 'global.anthropic.claude-sonnet-5-5', ...} = _surface({'available_models': [{'key': 'opus55', 'line': 'opus', 'rank': 3, 'id': 'global.anthropic.claude-opus-5-5', ...}, {'k...nnet', 'rank': 3, 'id': 'global.anthropic.claude-sonnet-5-5', ...}], 'custom_models': [], 'web_search_models': [], ...}, 'chat')
E    +  and   'The model check could not be read just now; the last reading this server made fails this model. Look again in a minute.' = settings_handler.UNREAD_WHY
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread
============================== 1 failed in 1.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread
============================== 1 passed in 1.81s ===============================
```

```
============================== 1 passed in 1.79s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (when the check row is unread, an admin is not told why a pick falls back under the verdicts last read).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
