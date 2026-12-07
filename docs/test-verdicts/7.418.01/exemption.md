---
item: 7.418.01
change: exemption all no-behaviour bde104d79f96
proposed_by: voc-lead/t19
reviewer: voc-eval3/1
sha: c9289346d9d6e61e46ddd0580a557df6bbd5b94e
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
---

## Reasons

Agreed. The reason's digest is bde104d79f96. Against its parent in the train, the release changes one test file (`lambda/engineering/connectors/test/test_engineering_workspace_scope.py`: the malformed-scope case now reloads `identity` itself with the checked read dropped from the module cache), the CHANGELOG, the registry, its decision record, the version files and the baseline's template hashes. No product file changes, so nothing executable can turn red on it. Its one test is 7.395.00's, re-recorded there at this train on its own break; I pre-judged the new form at 12:08 (red, DID NOT RAISE, with identity reading the scope alone, unchecked).
