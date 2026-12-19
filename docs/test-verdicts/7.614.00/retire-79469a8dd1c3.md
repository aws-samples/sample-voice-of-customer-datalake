---
item: 7.614.00
change: retire voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_every_locales_sentence_interpolates_the_mode_exactly_once
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
---

## Reasons

7.614.00's ruling of 12-18 moved this locale check into the frontend's own locale test (fableRetentionLocales.test.ts, a vitest that owns it, registered under 7.616.00); the pytest that read the nine locales' agents.json, which no product break reached, is gone. voc-eval rejected this id.
