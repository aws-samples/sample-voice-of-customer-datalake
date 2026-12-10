---
item: 7.522.00
change: exemption e2e no-user-flow e410b4d0b5ed
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Agreed. The reason's digest is e410b4d0b5ed. What changes is the s3_import ingestor skipping a processed/ file a trigger names (a reprocess still imports one) and M3's delta copying import-processed. The import API refuses any delete or reprocess under processed/ but a reprocess of an archived file (s3_import_handler.py `_deletable_key`, `_reprocessable_key`), and that reprocess is unchanged; only an operator or the migration writes there, so no page or user flow fires the changed path. The rule is held by its 9 accepted unit tests: the handler driven with the trigger's own event shape, the delta against moto.
