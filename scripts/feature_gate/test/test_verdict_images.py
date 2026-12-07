"""The engineering agent images' build files are product code (7.419.01): `voc-datalake/templates/orchestration/images/`
ships as those images (each language's Dockerfile, the shared `common/install-node.sh`), so a verdict's Break may touch
it as it touches lambda/; the rest of templates/ stays out."""
from __future__ import annotations

import pytest
from feature_gate import verdict


@pytest.mark.parametrize(('path', 'product'), [
    ('voc-datalake/templates/orchestration/images/common/install-node.sh', True),
    ('voc-datalake/templates/orchestration/images/python/Dockerfile', True),
    ('voc-datalake/templates/orchestration/images/rust/Dockerfile', True),
    ('voc-datalake/templates/orchestration/imagesx/a.sh', False),            # only the images folder itself
    ('voc-datalake/templates/orchestration/evals/bug-hunt-and-fix/cases/slug-cut-bug/repo/slugs.py', False),
    ('voc-datalake/templates/orchestration/bundle.json', False),             # templates/ beside images/ stays out
    ('voc-datalake/templates/orchestration/images/common/test/test_x.py', False),   # a test under it, as everywhere
])
def test_the_images_build_files_are_product_code_and_the_rest_of_templates_is_not(path: str, product: bool):
    assert verdict.is_product_path(path) is product
