---
item: 7.560.00
change: kind feature -> fix
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

The freeze routes' follow-up fixes what 7.557.00 left: POST /feature-requests and /supports were still the deployment's writes even with a header, so under M3's freeze another workspace's filing would have got a 503. Its regression case is that route under the freeze in another workspace, going on to its scope. The nine test rewrites beside it change no behaviour.
