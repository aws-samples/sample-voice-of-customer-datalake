---
item: 7.626.00
test: voc-datalake/lambda/shared/test/test_metadata_size_cap.py::test_a_form_responses_widest_metadata_passes
digest: a6e43cdbbc0ecde4ebc4df1b9df21c79e971314fc31592a9fd6d3b79a7add68d
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: f1d0083ff4e6a72d0bcff0e0e6fd8300da97e93a
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_metadata_size_cap.py::test_a_form_responses_widest_metadata_passes
```

## Reasons

- **No break makes it red at its own assertion; it can only error.** The test is `assert MessageMetadata.model_validate({...})`. `model_validate` returns a model, which is always truthy, or raises `ValidationError`.
  - **What I ran:** in a scratch tree on 7.626.00's working tree, `MAX_METADATA_BYTES` lowered to 100 KiB.
  - **What happened:** the call raises `pydantic_core.ValidationError`, surfacing at the test's line since pydantic's core has no Python frame. That's an exception from the code under test, not the assertion failing, so it is not red at the test's own assertion.
- **It does test a real rule:** no producer's widest metadata is refused. So the fix is small: make the refusal the test's own failure. For example:
  - `try: MessageMetadata.model_validate(meta) except ValidationError as e: pytest.fail(f'refused: {e}')`;
  - or assert on the outcome: `assert _errors(meta) == []` with a helper that returns `e.errors()`.

  Then the same break is red at the test's own line.
