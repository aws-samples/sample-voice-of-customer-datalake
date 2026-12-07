"""The plugins are product code (voc-eval, 2026-12-06 14:28; the Mac VoC 14:37): `voc-datalake/plugins/` ships as the
ingestion Lambdas (`plugins/<id>/` handlers, `plugins/_shared/base_ingestor.py`), so a verdict's Break may touch it as
it touches lambda/; its tests, their support and fixtures stay out, as under every product root."""
from __future__ import annotations

from pathlib import Path

import planted
import pytest
from feature_gate import resolve, verdict
from test_cli import decide, entry_of, register, verdict_for

BASE_INGESTOR = 'voc-datalake/plugins/_shared/base_ingestor.py'
BREAK_IN_PLUGINS = f"""diff --git a/{BASE_INGESTOR} b/{BASE_INGESTOR}
--- a/{BASE_INGESTOR}
+++ b/{BASE_INGESTOR}
@@ -1,2 +1,2 @@
 def tick(items):
-    return len(items)
+    return 0
"""


@pytest.mark.parametrize(('path', 'product'), [
    (BASE_INGESTOR, True),
    ('voc-datalake/plugins/webscraper/handler.py', True),
    ('voc-datalake/plugins/_shared/test/test_x.py', False),
    ('voc-datalake/plugins/webscraper/tests/conftest.py', False),
    ('voc-datalake/plugins/_shared/test/support.py', False),           # a test folder's support file, by its folder
    ('voc-datalake/plugins/webscraper/fixtures/page.html', False),
    ('voc-datalake/plugins/webscraper/sample_fixtures.json', False),   # a fixture by its name
    ('voc-datalake/pluginsx/a.py', False),                             # only the plugins folder itself
    ('voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py', False),   # a test beside its handler
    ('voc-datalake/plugins/web_reviews/evals/sites.json', False),      # the eval's seed data, by its folder
    ('voc-datalake/plugins/web_reviews/manifest.json', True),          # shipped and loaded with the plugin
    ('voc-datalake/plugins/web_reviews/evalsx/a.py', True),            # only the eval's own folder is kept out
    ('voc-datalake/plugins/_template/ingestor/handler.py', False),     # the scaffold, which no bundle ships
])
def test_the_plugins_are_product_code_and_their_tests_are_not(path: str, product: bool):
    assert verdict.is_product_path(path) is product


def test_a_plugin_tests_digest_keeps_its_helper_and_leaves_out_the_product_it_imports(repo: Path):
    # (resolve.py: the product files a test imports are what it proves, not the test; its own side stays in)
    planted.write(repo, BASE_INGESTOR, 'def tick(items):\n    return len(items)\n')
    planted.write(repo, 'voc-datalake/plugins/_shared/test/ingestor_fixtures.py', 'ITEMS = [1, 2]\n')
    planted.write(repo, 'voc-datalake/plugins/_shared/test/test_tick.py',
                  'from base_ingestor import tick\nfrom ingestor_fixtures import ITEMS\n\n\n'
                  'def test_tick():\n    assert tick(ITEMS) == 2\n')
    out = resolve.resolve(repo, {'runner': 'pytest', 'node': 'voc-datalake/plugins/_shared/test/test_tick.py::test_tick'})
    assert 'voc-datalake/plugins/_shared/test/ingestor_fixtures.py' in out.files
    assert BASE_INGESTOR not in out.files


def test_a_break_in_the_shared_base_ingestor_is_accepted(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write(repo, BASE_INGESTOR, 'def tick(items):\n    return len(items)\n')
    register(repo, '7.76.00', planted.PYTEST_ID)
    path = verdict_for(repo, sections={'Break': f'```diff\n{BREAK_IN_PLUGINS}```'})
    capsys.readouterr()
    assert decide(repo, 'accept', path) == 0, ''.join(capsys.readouterr())
    assert entry_of(repo, '7.76.00', 'unit')['accepted_by'] == 'eval-1/a'
