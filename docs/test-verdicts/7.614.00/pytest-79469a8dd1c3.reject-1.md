---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_every_locales_sentence_interpolates_the_mode_exactly_once
digest: 8599f02b1fac23bf65c2825adc8e424532bedbb1cfb17f8d01e60d648af0da2e
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_every_locales_sentence_interpolates_the_mode_exactly_once
```

## Reasons

1. **Moved: the test no longer exists under this id.** voc-mp-e's dccee25b8 (7.616.00) moved this locale check into the frontend's lockstep vitest, `frontend/src/i18n/fableRetentionLocales.test.ts`, as voc-lead ruled at 11:39 on 12-18: a pytest over the nine locales' agents.json had no product code a break could reach. On e25cf6149 with 7.616.00 applied, nothing runs under this id, so every check is false.
2. **For voc-lead:** this id is left for `review-change --retire`.
