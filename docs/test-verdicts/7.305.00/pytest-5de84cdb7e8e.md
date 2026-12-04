---
item: 7.305.00
test: voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py::test_each_reader_takes_its_workspace_by_name_with_no_default[load_brand_list]
digest: 300abbc9de9f629294bb5039cd9f660635df55984171be4608a925093b7ca27b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 0d60b9682
tree: a37d6d195ad83e37ce2a2de6e2b0e2a10a672f05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

S1c-c's remaining readers name their scope (precondition 2 of the migration into `default`): Radar's keys,
settings, brand list and brand labels, the categories' raw and named config, the All view, the scan settings view and
the hidden names take `workspace` keyword-only with no default, so a call that leaves it out fails at once instead of
reading the deployment's rows; their nine modules join the keyword guard's `GUARDED`, and every caller names the
scope it already used. No behaviour change.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py::test_each_reader_takes_its_workspace_by_name_with_no_default[load_brand_list]'
```

Every run below is this command, run from the root of a scratch tree checked out at 0d60b9682 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The brand list's `workspace` gets back a default (the deployment's). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_brands.py
+++ b/voc-datalake/lambda/shared/radar_brands.py
@@ -238,1 +238,1 @@
-def load_brand_list(table: Any, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
+def load_brand_list(table: Any, *, workspace: WorkspaceScope | None = None) -> list[dict[str, Any]]:
```

## Red

```
_ test_each_reader_takes_its_workspace_by_name_with_no_default[load_brand_list] _
<scratch>/voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py:42: in test_each_reader_takes_its_workspace_by_name_with_no_default
    assert parameter.default is inspect.Parameter.empty
E   assert None is <class 'inspect._empty'>
E    +  where None = <Parameter "workspace: 'WorkspaceScope | None' = None">.default
E    +  and   <class 'inspect._empty'> = <class 'inspect.Parameter'>.empty
E    +    where <class 'inspect.Parameter'> = inspect.Parameter
FAILED <scratch>/voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py::test_each_reader_takes_its_workspace_by_name_with_no_default[load_brand_list]
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py::test_each_reader_takes_its_workspace_by_name_with_no_default[load_brand_list]
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: `load_brand_list` takes `workspace` keyword-only, with no default.
- **real_path**: the reader's own signature, read with `inspect` from the module that runs (`shared/radar_*.py`).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected parameter kind and default are the test's literals (`KEYWORD_ONLY`, no default),
  compared with the signature the code declares.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved.
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
