---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_design_tool_tokens_are_the_settings_routes
digest: 8b6667bff8d2dc6e7fac203f1c5509b1112f881f7ba37a94c31dc6480d5d6f64
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's plugins step, the last of the review notes of 7.366.00 and 7.367.00: the shared secret's keys are given to their plugins over every plugin the checkout has, so a plugin the deployment's ceili…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_design_tool_tokens_are_the_settings_routes
```

## Break

In `scripts/workspaces/migrate_copy.py`, `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)` made `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)[:1]`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..ed2214df0 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -634,7 +634,7 @@ def _migrate_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str,
 DESIGN_TOOLS: Final = 'design-tools'
 #: The tokens the design integrations secret holds (lib/stacks/core-cdn.ts; shared/design_references.py reads them):
 #: the settings route's list (shared/workspace_credentials.py ``DESIGN_TOOLS_TOKENS``).
-DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)
+DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)[:1]
 WOULD_COPY_DESIGN_TOOLS: Final = 'would_copy_design_tools'
 DESIGN_TOOLS_COPIED: Final = 'design_tools_copied'
 #: Default already holds tokens that are not the deployment's: left as they are, the step stops.
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
_____________ test_the_design_tool_tokens_are_the_settings_routes ______________
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:100: in test_the_design_tool_tokens_are_the_settings_routes
    assert tuple(DESIGN_TOOLS_TOKENS) == script.DESIGN_TOKEN_KEYS
E   AssertionError: assert ('figma_token...github_token') == ('figma_token',)
E     
E     Left contains one more item: 'github_token'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_design_tool_tokens_are_the_settings_routes
========================= 1 failed, 10 passed in 0.41s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

What it asserts: test the design tool tokens are the settings routes. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)` made `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)[:1]`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
