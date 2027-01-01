"""The python and node images' ready.sh hooks warm the gate's own tools at this repository's pins: the python one
at the versions voc-datalake/requirements-dev.txt pins (its own comment says so), so a bump there that leaves ready.sh
behind is caught here (ruff 0.17.3 stayed in it when main's 0.17.6 was taken: this pins slice's review, 7.423.01);
the node one at voc-datalake/package.json's."""
import json
import re
from pathlib import Path

DATALAKE = Path(__file__).resolve().parents[4]
READY = DATALAKE / 'templates' / 'orchestration' / 'images' / 'python' / 'ready.sh'
DEV = DATALAKE / 'requirements-dev.txt'


def _exact_pins(text: str) -> dict[str, str]:
    """name -> version of every ``name==version``, the name normalised as PEP 503 does (case, and runs of -_. as -)."""
    found = re.findall(r'(?<![\w.-])([A-Za-z0-9_.-]+)==([0-9][\w.]*)', text)
    return {re.sub(r'[-_.]+', '-', name).lower(): version for name, version in found}


def test_every_exact_pin_ready_sh_prefetches_is_requirements_devs_own_where_it_pins_it_exactly() -> None:
    prefetched = _exact_pins(READY.read_text(encoding='utf-8'))
    dev = _exact_pins(DEV.read_text(encoding='utf-8'))
    assert 'ruff' in prefetched
    assert 'ruff' in dev
    assert {name: version for name, version in prefetched.items() if name in dev and dev[name] != version} == {}


NODE_READY = DATALAKE / 'templates' / 'orchestration' / 'images' / 'node' / 'ready.sh'


def test_the_node_image_warms_the_typescript_tools_at_the_repositorys_own_pins() -> None:
    """(8.00.00 fix: engineering-21) The node image's ready.sh warmed typescript@5, eslint@9 and vitest@3, majors
    behind what this repository and its gate brief pin: every tool it warms is at voc-datalake/package.json's pin."""
    warmed = dict(re.findall(r'\b(typescript|eslint|vitest)@(\S+)', NODE_READY.read_text(encoding='utf-8')))
    pins = json.loads((DATALAKE / 'package.json').read_text(encoding='utf-8'))['devDependencies']
    assert set(warmed) == {'typescript', 'eslint', 'vitest'}
    assert {tool: version for tool, version in warmed.items() if pins.get(tool) != version} == {}
