---
item: 7.624.00
change: retire voc-datalake/lambda/stream/src/bedrock/model-pick.test.ts::the shared cases (model_pick_cases.json), as Python runs them > reads a fixture that holds cases (an emptied one is red, never a silent pass)
proposed_by: voc-lead
reviewer: voc-eval/248
sha: d66fc1a34
tree: 52057d52468500d07a9a28675fbf11ce3f594ad4
---

## Reasons

a test of the fixture: it checks only that model_pick_cases.json holds cases (expect(fixture.cases.length).toBeGreaterThan(0)), so no product line decides it; it stays in the file; voc-eval2 rejected it
