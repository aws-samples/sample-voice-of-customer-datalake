---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: 0ee8a7e70cadd35617add4bad94884337840c431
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out
```

## Reasons

1. **A record of this id can't stand.** On voc-mp-work (243444ff4 with 7.617.00's hand-overs applied, unstaged), voc-mp-e's price-read follow-up (12-19 21:24) parametrises `test_rows_of_another_model_are_left_out` over three models (`another`, `nearest`, `suffixed`). The gate refuses a record of the bare id: "parametrized: register one case". So this entry's checks are all false as it stands.
2. **Its rule is held, one case at a time.** Each case is the same check on another model's rows: the nearest neighbour (Fable 5.1), a name that only starts with Fable 5.2's, and another model. The break "a model whose name only starts with Fable 5.2's is read as Fable 5.2" turns only `[suffixed]` red, at its own `pytest.raises`, and green 3/3 restored. I record that case once it's registered.
3. **For voc-lead:** this bare id is left for `review-change --retire` (your 22:00), then `[suffixed]` registered in its place. Its earlier record (voc-eval/248, 12-19) stands as it was.
