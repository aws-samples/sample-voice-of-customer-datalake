"""What the plan-rule tests share (test_plan_wait_rules.py, test_plan_choice_rules.py): the plan fixtures, every pack, and
the validator's errors for an administrator with every pack."""
import json
from pathlib import Path

from shared.plan_schema import validate_plan

PLANS = Path(__file__).parent / 'fixtures' / 'plans'
ALL_PACKS = ['core', 'insights', 'project', 'forms', 'prioritization', 'scrapers', 'settings', 'memory', 'agents',
             'company']


def fixture(name: str) -> dict:
    return json.loads((PLANS / f'{name}.json').read_text(encoding='utf-8'))['plan']


def errors_of(plan: dict) -> list[dict]:
    return validate_plan(plan, is_admin=True, packs_allowed=ALL_PACKS)[1]
