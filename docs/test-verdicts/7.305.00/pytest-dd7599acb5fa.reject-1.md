---
item: 7.305.00
test: voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py::test_the_readers_modules_are_guarded[shared.api]
digest: 0e06612c45848af7bf658c6b6364db0714e798fc263db7b9b7c432d34d0c7fbe
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 023d3ae9c
tree: 91695a8a0aceb13ce5403aa2201088c48b11cde3
checks:
  tests_item: true
  real_path: false
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_s1cc_readers_guarded.py::test_the_readers_modules_are_guarded[shared.api]'
```

## Reasons

1. **It reads no product code, so no product break can turn it red.** The test asserts `module.__name__ in GUARDED`:
   `shared.api`'s module name, which is fixed by its path, against `GUARDED`, a constant in a test file
   (`lambda/shared/test/test_project_workspace_keyword.py`, the keyword guard's own list). Nothing in `lambda/` or the
   product roots changes its answer. The one way to make it red is to edit that test file, which is not a product
   break. So real_path and fails_on_break are false. The hand-over counts "the modules left out of GUARDED" among its
   one-part breaks, but leaving a module out of `GUARDED` weakens a test, not the product.
2. **What it means to pin is already held where it can fail.** The keyword guard
   (`test_project_workspace_keyword.py::test_every_call_passes_its_workspace` and
   `test_workspace_is_a_required_keyword[...]`, accepted under other items) is what fails when a reader of a module
   in `GUARDED` is called without its scope, or keeps a default. A module's place in `GUARDED` is that suite's
   configuration, reviewed with it.
3. **Fix:** drop this parametrized test from 7.316.00's registry entry (it was never accepted, so `register
   --replace` or removing the entry is open to its author). Or replace it with a test that reads the product, for
   example one that fails when a guarded reader is called without `workspace=` (the keyword guard's own case for
   `shared.api`). This item's other three registered tests are accepted, each on a product break.

No break was needed for this verdict: what it rejects is the test's own target, read on the author's committed tree.
