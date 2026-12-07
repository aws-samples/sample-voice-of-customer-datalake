"""The python image's ready.sh prefetches the gate's own tools at the versions voc-datalake/requirements-dev.txt pins
(its own comment says so): a bump there that leaves ready.sh behind is caught here (ruff 0.17.3 stayed in it when
main's 0.17.6 was taken: this pins slice's review, 7.423.01)."""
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
