---
item: 7.466.01
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

A fix to 7.436.00's import-processed step: an archived object whose restore expired between the listing and the GET now stops the step as object_archived instead of a raw InvalidObjectState. No new behaviour; the test that pins it is red with the fix removed.

**Reviewed (voc-eval2/1, train 28 at f8fa1920e): agreed, `fix`.** The change maps one S3 refusal (`InvalidObjectState` on the GET) to the step's existing named stop (`object_archived`, counted, never a key) in the object helpers and in a copy step's page (`_stopped_fields`), and lets every other error of the GET go up as it is. It adds no step, route or outcome. Its 4 registered tests are each red at their own assertion on a break of that mapping (named as `object_changed`; named by its parent refusal; every error mapped), then green 3x.
