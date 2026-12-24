"""Every reader of a cancelled transaction's per-entry codes takes them from ``shared.aws``, never by literal.

``shared.aws`` holds the two codes a ``TransactionCanceledException``'s ``CancellationReasons`` name for an entry,
``CONDITION_FAILED`` (``'ConditionalCheckFailed'``) and ``TRANSACTION_CONFLICT`` (``'TransactionConflict'``). A module
that spells them again can drift from them unseen (a typo, a code renamed in one place). Checked on the AST of
production code under ``lambda/``, ``plugins/`` and ``scripts/``: a string constant equal to either code is allowed
only in ``shared/aws.py``, where it is defined. Tests keep their literals: their fake AWS answers spell the wire's codes.
"""
import ast
from pathlib import Path

LAMBDA_ROOT = Path(__file__).resolve().parents[2]
DATALAKE = LAMBDA_ROOT.parent
SOURCE_ROOTS = (LAMBDA_ROOT, DATALAKE / 'plugins', DATALAKE / 'scripts')
HOME = LAMBDA_ROOT / 'shared' / 'aws.py'
CODES = frozenset({'ConditionalCheckFailed', 'TransactionConflict'})
#: Folders that hold no production source: tests, and what installs or builds put beside it (a Lambda layer's
#: ``python/`` build output, the CDK's ``cdk.out``).
_SKIPPED_DIRS = frozenset({'test', 'tests', 'node_modules', '.venv', 'cdk.out', '__pycache__'})
_LAYER_BUILD = ('layers',)


def _is_production(path: Path) -> bool:
    parts = path.parts
    in_layer_build = 'python' in parts and any(part in _LAYER_BUILD for part in parts)
    return not (_SKIPPED_DIRS & set(parts) or in_layer_build or path.name.startswith('test_')
                or path.name.endswith('_test.py') or path.name == 'conftest.py')


def _codes_in(path: Path) -> list[int]:
    return [node.lineno for node in ast.walk(ast.parse(path.read_text(), filename=str(path)))
            if isinstance(node, ast.Constant) and node.value in CODES]


def _scan() -> tuple[list[str], dict[Path, int]]:
    """The literal readers found, and how many production files each root held (so an empty scan cannot pass)."""
    found: list[str] = []
    scanned: dict[Path, int] = {}
    for root in SOURCE_ROOTS:
        scanned[root] = 0
        for path in sorted(root.rglob('*.py')):
            if path == HOME or not _is_production(path.relative_to(DATALAKE)):
                continue
            scanned[root] += 1
            found += [f'{path.relative_to(DATALAKE)}:{line}' for line in _codes_in(path)]
    return found, scanned


def test_no_production_module_spells_a_cancellation_code_of_its_own():
    found, scanned = _scan()
    assert all(root.is_dir() and count > 10 for root, count in scanned.items()), scanned
    assert len(_codes_in(HOME)) == 2   # the matcher fires, and the codes' home still defines both
    assert found == []
