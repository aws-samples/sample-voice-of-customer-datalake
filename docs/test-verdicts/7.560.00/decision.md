---
item: 7.560.00
change: kind feature -> fix
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
---

## Reasons

The freeze routes' follow-up fixes what 7.557.00 left: POST /feature-requests and /supports were still the deployment's writes even with a header, so under M3's freeze another workspace's filing would have got a 503. Its regression case is that route under the freeze in another workspace, going on to its scope. The nine test rewrites beside it change no behaviour.
