"""seed_once.py: a world seeded once is restored, a copy, until its age limit or its day runs out; and every seam-off
world (cross_workspace_worlds.py) restored holds what its seeding wrote."""
import boto3
import cross_workspace_worlds as worlds
import pytest
from cross_workspace_worlds import table_snapshot
from moto import mock_aws
from moto_state import REGION
from seed_once import SeededStores, SeedOnce


class _Clock:
    """A clock and a day the test moves."""

    def __init__(self) -> None:
        self.now = 100.0
        self.day = 'day-1'


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


def _stores(clock: _Clock, seeds: list[int], max_age: float = 10.0) -> SeededStores:
    """Stores whose seed writes one row naming how many seeds ran before it."""

    def seed() -> None:
        seeds.append(len(seeds))
        table = boto3.resource('dynamodb', region_name=REGION).create_table(
            TableName='t', KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'}], BillingMode='PAY_PER_REQUEST')
        table.put_item(Item={'pk': f'seed-{len(seeds)}'})

    return SeededStores(seed, max_age=max_age, epoch=lambda: clock.day, clock=lambda: clock.now)


def _rows() -> list[str]:
    items = boto3.resource('dynamodb', region_name=REGION).Table('t').scan().get('Items', [])
    return sorted(str(item['pk']) for item in items)


def _build(stores: SeededStores) -> list[str]:
    with mock_aws():
        stores()
        return _rows()


def test_nothing_is_kept_before_the_first_seeding(clock):
    assert SeedOnce[None](clock=lambda: clock.now).fresh() is None


def test_a_second_build_restores_the_first_without_seeding_again(clock):
    seeds: list[int] = []
    stores = _stores(clock, seeds)
    assert _build(stores) == ['seed-1']
    clock.now += 9
    assert _build(stores) == ['seed-1']
    assert seeds == [0]


def test_a_write_in_a_restored_world_never_reaches_the_next(clock):
    seeds: list[int] = []
    stores = _stores(clock, seeds)
    _build(stores)
    with mock_aws():
        stores()
        boto3.resource('dynamodb', region_name=REGION).Table('t').put_item(Item={'pk': 'written'})
    assert _build(stores) == ['seed-1']


def test_a_world_past_its_age_limit_is_seeded_again(clock):
    seeds: list[int] = []
    stores = _stores(clock, seeds)
    _build(stores)
    clock.now += 10
    assert _build(stores) == ['seed-2']
    assert seeds == [0, 1]
    assert stores.kept is not None
    assert stores.kept.at == clock.now


def test_a_world_seeded_on_another_day_is_seeded_again(clock):
    seeds: list[int] = []
    stores = _stores(clock, seeds, max_age=float('inf'))
    _build(stores)
    clock.day = 'day-2'
    assert _build(stores) == ['seed-2']
    assert stores.kept is not None
    assert stores.kept.epoch == 'day-2'


def test_a_kept_value_comes_back_with_the_world(clock):
    once = SeedOnce[dict[str, str]](clock=lambda: clock.now, epoch=lambda: clock.day)
    with mock_aws():
        kept = once.keep({'B': 'shr_b'})
    assert once.fresh() is kept
    assert kept.value == {'B': 'shr_b'}


def _seeded_stores() -> list[SeededStores]:
    """Every seed-once store of the seam-off worlds (cross_workspace_worlds.py)."""
    return [value for value in vars(worlds).values() if isinstance(value, SeededStores)]


#: The worlds that seed moto's Secrets Manager and SSM (a secret's version id is new each time), which moto_state.py
#: does not keep: only their two workspaces are restored, the rest is seeded at every build as before.
_SEEDED_AT_EVERY_BUILD = frozenset({worlds.integrations_world, worlds.scrapers_world})
_RESTORED_WORLDS = sorted(set(worlds.WORLDS.values()) - _SEEDED_AT_EVERY_BUILD, key=lambda world: world.__name__)


@pytest.fixture
def unseeded(monkeypatch: pytest.MonkeyPatch) -> None:
    """No seam-off world kept from another test: each world's next build seeds."""
    for stores in _seeded_stores():
        monkeypatch.setattr(stores, 'kept', None)


@pytest.mark.usefixtures('unseeded')
@pytest.mark.parametrize('world', _RESTORED_WORLDS, ids=lambda world: world.__name__)
def test_a_restored_seam_off_world_holds_what_its_seeding_wrote_row_for_row(world, lambda_context):
    """Each seam-off world's second build restores its first (no seeding again) and its stores read the same in
    ``table_snapshot``: every row, object, parameter and secret."""
    with world(lambda_context):
        seeded = table_snapshot()
    kept = [stores.kept for stores in _seeded_stores()]
    with world(lambda_context):
        restored = table_snapshot()
    assert [stores.kept for stores in _seeded_stores()] == kept
    assert restored == seeded


def test_the_snapshot_reads_the_mock_it_is_called_in(clock):
    """``table_snapshot`` keeps its clients for the process: in a later mock it reads that mock's stores alone."""
    seeds: list[int] = []
    stores = _stores(clock, seeds)
    with mock_aws():
        stores()
        first = table_snapshot()
    with mock_aws():
        boto3.client('s3', region_name=REGION).create_bucket(Bucket='later')
        later = table_snapshot()
    assert first['t']
    assert 't' not in later
    assert 's3://later' in later
    assert 's3://later' not in first
