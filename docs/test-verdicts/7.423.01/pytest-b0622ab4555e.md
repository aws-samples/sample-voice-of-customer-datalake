---
item: 7.423.01
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py::test_every_exact_pin_ready_sh_prefetches_is_requirements_devs_own_where_it_pins_it_exactly
digest: 4f0fac13e0a5da4c7c31754ba95db75149c6785699e6404f603cb0a91eba5441
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 05fd5383d
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Main's four held-back Python pins, as one slice (7.406.00's "Held back"; the Mac's 02:21 decision and 10:00 and 17:07 orders): 7.05.01 to 7.05.03's Powertools, pydantic and ruff (#571, #565, #564, th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py::test_every_exact_pin_ready_sh_prefetches_is_requirements_devs_own_where_it_pins_it_exactly
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 23's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 05fd5383d, for voc-eval2, whose session was not running.

## Break

The python image's ready.sh prefetches ruff 0.17.3 again, behind requirements-dev.txt's 0.17.6.

```diff
diff --git a/voc-datalake/templates/orchestration/images/python/ready.sh b/voc-datalake/templates/orchestration/images/python/ready.sh
--- a/voc-datalake/templates/orchestration/images/python/ready.sh
+++ b/voc-datalake/templates/orchestration/images/python/ready.sh
@@ -5,6 +5,6 @@
 set -eu
 # Hooks run as root before any repository code: never from a directory a repository can write.
 cd /
-python3 -m pip download --quiet --dest "${PIP_CACHE_DIR}/wheels" ruff==0.17.6 pytest==9.2.0 vulture==2.16
+python3 -m pip download --quiet --dest "${PIP_CACHE_DIR}/wheels" ruff==0.17.3 pytest==9.2.0 vulture==2.16
 python3 -c 'import sys; assert sys.version_info >= (3, 12)'
 chown -R code:work /opt/voc/cache
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py:23: in test_every_exact_pin_ready_sh_prefetches_is_requirements_devs_own_where_it_pins_it_exactly
E   AssertionError: assert {'ruff': '0.17.3'} == {}
E     
E     Left contains 1 more item:
E     {'ruff': '0.17.3'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py::test_every_exact_pin_ready_sh_prefetches_is_requirements_devs_own_where_it_pins_it_exactly
========================= 1 failed, 1 warning in 0.19s =========================
```

## Green

After `ready.sh` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images_dev_pins.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every exact pin the python image's ready.sh prefetches is requirements-dev.txt's own where that file pins the tool exactly (ruff in both), so a bump of one never leaves the image behind.
- **Real path.** The real ready.sh and requirements-dev.txt, read as they ship; nothing mocked.
- **Not a tautology.** The expected pins are the files' own; the test compares two shipped files, not a literal.
- **Fails on the break.** With the break (ready.sh prefetches ruff 0.17.3 again, behind requirements-dev.txt's 0.17.6), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 23 as 7.423.01 (at 05fd5383d, tree 181c6eb7), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
