---
item: 7.626.00
test: voc-datalake/lambda/shared/test/test_network_guard.py::test_a_test_that_fails_of_its_own_keeps_its_error_with_the_guards_words
digest: 2de73ea5c26d0b3358cb43465295474124979daf788280177dee75e65fb0223c
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_network_guard.py::test_a_test_that_fails_of_its_own_keeps_its_error_with_the_guards_words
```

## Reasons

1. **No product line decides this test.** The gate's accept refuses its recorded Break, which is in test support: `lambda/shared/test/network_guard.py`, the pytest plugin 7.626.00 adds (for one of the eight, `scripts/validate.sh`'s pytest step that loads it). The gate holds product code to voc-datalake/lambda, frontend/src, lib, plugins and the operator scripts, tests, test support and fixtures excluded, so `real_path` is false.
2. **It is a sound test of the guard,** red on a break of the guard's rule and green 3/3 in my pre-judge, and stays in its file, run by every validate. Every API, processor and plugin test the validate runs under the guard keeps it honest too.
3. **For voc-lead:** rejected under your 08:14 ruling (a) (a test of test code), for `review-change --retire` from 7.626.00's registry, with voc-eval as the reviewer.
