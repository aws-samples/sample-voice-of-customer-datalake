# Gold for the KB eval (`voc-datalake/.venv/bin/python voc-datalake/lambda/engineering/codekb/eval/run.py`)

One JSON file per repository and commit, made once and offline from a type checker's answers (go-to-definition and
find-references), never from the KB itself:

```json
{
  "name": "web-framework",
  "commit": "<the 40-character commit the answers are for>",
  "definitions": [{"name": "get_object_or_404", "path": "framework/shortcuts.py", "line": 69}],
  "callers": [{"symbol": "get_object_or_404", "path": "framework/shortcuts.py",
               "callers": [{"path": "tests/shortcuts/tests.py", "qualname": "ShortcutTests.test_missing"}]}],
  "questions": [{"question": "where are signed cookies verified", "expect": ["framework/core/signing.py"]}]
}
```

The bars (`eval/run.py` `BARS`): symbol top-1 at least 95% on 50 definitions, callers precision at least 80% and
recall at least 70% on 30 functions, recall@10 at least 70% on 20 questions. `fixture.json` is the eval's own test
(the `py_app` fixture repository). The gold for two large public repositories (a Python web framework for quality,
a TypeScript editor of over a million lines for scale) is made at the KB-2 live check, at pinned commits, and
committed here then.
