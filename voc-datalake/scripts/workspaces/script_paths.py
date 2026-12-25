"""The one place an operator script in this folder gets ``lambda/`` on ``sys.path`` (7.605.00): each script with a
``__main__`` imports this first, after its own folder, so ``shared.*`` resolves from a clean checkout
(``cd voc-datalake && .venv/bin/python scripts/workspaces/<x>.py``, no PYTHONPATH), whichever module of this folder
reads ``shared`` first. The scripts' own modules that a script loads by name (migrate_close, migrate_mark and the
rest) need nothing of their own: the script that loads them has already imported this. lambda/shared/test/test_operator_scripts_start_clean.py runs every such script that way."""
from __future__ import annotations

import sys
from pathlib import Path

#: ``voc-datalake/lambda``: ``shared.*``, as the Lambda functions import it.
LAMBDA_DIR: str = str(Path(__file__).resolve().parents[2] / 'lambda')
#: ``voc-datalake/scripts``: what every operator script shares (``operator_common.py``), searched last so none of its
#: folders (memory/, projects/, retention/) can stand in for a module of the same name.
SCRIPTS_DIR: str = str(Path(__file__).resolve().parents[1])

if LAMBDA_DIR not in sys.path:
    sys.path.insert(0, LAMBDA_DIR)
if SCRIPTS_DIR not in sys.path:
    sys.path.append(SCRIPTS_DIR)
