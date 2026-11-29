---
item: 7.181.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/80
sha: 847fb881c
tree: be3f0fbbb66168c8a9a52d44829a04ab136f2eb4
---

## Reasons

A fix to 7.154.00's erasure listing (TENETS.md D5): a stored link under the erased source's own folder (raw/{source}/), met during that source's whole-source erasure, was listed for review although the erasure's sweep deletes it, so the review list named a file the run itself deleted. jobs/retention/copies.py's extra branch is removed, so every linked key goes through _one_upload, which leaves such a key to the sweep and lists every other one it keeps; what is deleted does not change (a whole-source erasure is deployment-only and deletes only raw/csv_upload/ and raw/json_upload/, each an upload file of a deployment item's own scope). Its proof is two unit tests on the erasure job: a foreign link listed and never deleted (red when the deleting rule is loosened), and a link under the source's folder swept and not listed (red with the branch back).
