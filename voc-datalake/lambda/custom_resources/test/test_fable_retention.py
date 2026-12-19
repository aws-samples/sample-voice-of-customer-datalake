"""(7.614.00) The Bedrock data retention resource (the design note's section 7, test 9; custom_resources/fable_retention/,
lib/stacks/engineering-fable-retention.ts).

On create and update, switch on: the account's mode in the region is read; from ``inherit`` or ``default``
``aws_review`` is put, and any other mode (``none`` too) is left as found; the mode is read back (after a put up to three
times, a short wait between) and must be the one expected. Then, only where the mode read back is ``aws_review``,
Fable 5.2's agreement is accepted when its availability is not ``AVAILABLE``, best effort: a failure there is reported,
never a failed deploy. Switch off: reads only. Delete: no call at all. The handler refuses, before any call, a region
other than its own and a model other than Fable's; after those checks no failure fails the deploy, on a Create as on an
Update: each is recorded (the mode, ``unknown``, or a refused put's record) with a notice that says why and what to do.
A fake client throughout: no network, no AWS call.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from custom_resources.fable_retention import fable_retention as resource
from engineering.runtime.harness.model_choice import retention_set

REGION = 'us-west-2'
FABLE = 'anthropic.claude-fable-5-2'
OPERATIONS = ['GetAccountDataRetention', 'PutAccountDataRetention', 'GetFoundationModelAvailability',
              'ListFoundationModelAgreementOffers', 'CreateFoundationModelAgreement']


class Denied(Exception):
    """botocore's ``ClientError`` shape for a denied call (the handler reads ``response`` only)."""

    def __init__(self, operation: str) -> None:
        super().__init__(f'An error occurred (AccessDeniedException) when calling the {operation} operation')
        self.response = {'Error': {'Code': 'AccessDeniedException', 'Message': 'not authorized'}}


class FakeBedrock:
    """The bedrock control plane's calls the resource makes, each recorded. ``mode``: the account's; ``read_backs``:
    what each read after a put answers in turn (none: the mode put); ``agreement``: the availability's status before
    and after an agreement; ``offers``: the agreement offers listed; ``denied``: the calls refused as AccessDenied;
    ``broken``: the agreement calls that fail; ``operations``: the SDK's bedrock operations."""

    def __init__(self, mode: str | None, *, read_backs: list[str | None] | None = None,
                 agreement: tuple[str, str] = ('AVAILABLE', 'AVAILABLE'), offers: list[dict[str, str]] | None = None,
                 denied: frozenset[str] = frozenset(), broken: frozenset[str] = frozenset(),
                 operations: list[str] | None = None) -> None:
        self.mode, self.read_backs, self.agreement = mode, list(read_backs or []), list(agreement)
        self.offers = [{'offerToken': 'offer-token-1'}] if offers is None else offers
        self.denied, self.broken = denied, broken
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.meta = SimpleNamespace(service_model=SimpleNamespace(
            operation_names=OPERATIONS if operations is None else operations))
        self.agreed = self.put = False

    def _call(self, name: str, kwargs: dict[str, Any]) -> None:
        self.calls.append((name, kwargs))
        if name in self.denied:
            raise Denied(name)
        if name in self.broken:
            raise RuntimeError(f'{name} failed')

    def get_account_data_retention(self, **kwargs: Any) -> dict[str, Any]:
        self._call('get_account_data_retention', kwargs)
        if self.put and self.read_backs:
            read_back = self.read_backs.pop(0)
            return {} if read_back is None else {'mode': read_back}
        return {} if self.mode is None else {'mode': self.mode}

    def put_account_data_retention(self, **kwargs: Any) -> dict[str, Any]:
        self._call('put_account_data_retention', kwargs)
        self.mode, self.put = kwargs['mode'], True
        return {'mode': kwargs['mode']}

    def get_foundation_model_availability(self, **kwargs: Any) -> dict[str, Any]:
        self._call('get_foundation_model_availability', kwargs)
        status = self.agreement[1] if self.agreed else self.agreement[0]
        return {'modelId': kwargs['modelId'], 'agreementAvailability': {'status': status}}

    def list_foundation_model_agreement_offers(self, **kwargs: Any) -> dict[str, Any]:
        self._call('list_foundation_model_agreement_offers', kwargs)
        return {'modelId': kwargs['modelId'], 'offers': self.offers}

    def create_foundation_model_agreement(self, **kwargs: Any) -> dict[str, Any]:
        self._call('create_foundation_model_agreement', kwargs)
        self.agreed = True
        return {'modelId': kwargs['modelId']}

    def names(self) -> list[str]:
        return [name for name, _ in self.calls]


#: The deploy output's sentence as the stack passes it (engineering-fable-retention.ts FABLE_RETENTION_SENTENCE).
NOTICE = 'This deployment sets Amazon Bedrock\'s data retention in us-west-2 to aws_review for the whole account.'


def _event(request: str = 'Create', set_mode: str = 'true', **extra: str) -> dict[str, Any]:
    return {'RequestType': request, 'PhysicalResourceId': f'fable-retention-{REGION}',
            'ResourceProperties': {'region': REGION, 'setMode': set_mode, 'fableModelId': FABLE, 'notice': NOTICE,
                                   **extra}}


def _deployed(call: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """The handler's answer; any exception is a failed deploy, failed at this assertion (past the property checks,
    nothing may fail the deploy)."""
    try:
        return call()
    except Exception as error:  # noqa: BLE001 - every exception here is the failure this asserts against
        pytest.fail(f'a failed deploy: {error!r}')


def _handled(client: FakeBedrock, event: dict[str, Any], sleeps: list[float] | None = None) -> dict[str, Any]:
    """The handler on ``client`` as it is: a refusal of the properties raises."""
    regions: list[str] = []

    def factory(region: str) -> FakeBedrock:
        regions.append(region)
        return client

    waited = [] if sleeps is None else sleeps
    answer = resource.handler(event, None, client_factory=factory, sleep=waited.append, function_region=REGION)
    assert regions in ([REGION], [])
    return answer


def _run(client: FakeBedrock, event: dict[str, Any], sleeps: list[float] | None = None) -> dict[str, Any]:
    """The handler on ``client``, never a failed deploy (``_deployed``)."""
    return _deployed(lambda: _handled(client, event, sleeps))


def _data(answer: dict[str, Any]) -> dict[str, Any]:
    """The answer's ``Data`` without its ``notice`` and ``record`` (their own tests below)."""
    return {key: value for key, value in answer.get('Data', {}).items() if key not in ('notice', 'record')}


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
@pytest.mark.parametrize('lower', ['inherit', 'default'])
def test_a_mode_below_aws_review_is_set_to_it_read_back_and_recorded(lower, request_type):
    client = FakeBedrock(lower)
    answer = _run(client, _event(request_type))
    assert client.calls[:3] == [('get_account_data_retention', {}),
                                ('put_account_data_retention', {'mode': 'aws_review'}),
                                ('get_account_data_retention', {})]
    assert _data(answer) == {'mode': 'aws_review', 'modeFound': lower, 'put': 'true', 'agreement': 'AVAILABLE'}
    assert answer.get('PhysicalResourceId') == f'fable-retention-{REGION}'


def test_the_lower_modes_are_exactly_inherit_and_default():
    # (the lead's ruling, 12-17: `none` is an owner's choice of no retention, never overwritten)
    assert resource.LOWER == ('inherit', 'default')


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
def test_aws_review_already_is_never_put(request_type):
    client = FakeBedrock('aws_review')
    answer = _run(client, _event(request_type))
    assert 'put_account_data_retention' not in client.names()
    assert _data(answer) == {'mode': 'aws_review', 'modeFound': 'aws_review', 'put': 'false', 'agreement': 'AVAILABLE'}


@pytest.mark.parametrize('found', ['none', 'provider_data_share', 'a_mode_from_the_future'])
def test_any_other_mode_is_left_as_found_and_recorded_and_no_agreement_is_accepted(found):
    client = FakeBedrock(found, agreement=('NOT_AVAILABLE', 'NOT_AVAILABLE'))
    answer = _run(client, _event())
    assert 'put_account_data_retention' not in client.names()
    # (Fable cannot run at this mode: its agreement waits for aws_review, only read)
    assert 'create_foundation_model_agreement' not in client.names()
    assert _data(answer) == {'mode': found, 'modeFound': found, 'put': 'false', 'agreement': 'NOT_AVAILABLE'}


def test_switched_off_it_only_reads_never_a_put_nor_an_agreement():
    client = FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'NOT_AVAILABLE'))
    answer = _run(client, _event(set_mode='false'))
    # (the mode read once, nothing changed to read back; the availability read)
    assert client.names() == ['get_account_data_retention', 'get_foundation_model_availability']
    assert _data(answer) == {'mode': 'inherit', 'modeFound': 'inherit', 'put': 'false', 'agreement': 'NOT_AVAILABLE'}


def test_delete_makes_no_call_at_all():
    client = FakeBedrock('aws_review')
    answer = _run(client, _event('Delete'))
    assert client.calls == []
    assert answer.get('PhysicalResourceId') == f'fable-retention-{REGION}'


def test_the_read_back_after_a_put_is_read_up_to_three_times_before_it_counts():
    sleeps: list[float] = []
    client = FakeBedrock('default', read_backs=['default', 'default', 'aws_review'])
    answer = _run(client, _event(), sleeps)
    assert client.names()[:5] == ['get_account_data_retention', 'put_account_data_retention',
                                  'get_account_data_retention', 'get_account_data_retention',
                                  'get_account_data_retention']
    assert _data(answer)['mode'] == 'aws_review'
    assert sleeps == [resource.READ_BACK_WAIT_SECONDS] * 2


@pytest.mark.parametrize(('denied', 'said'), [('get_account_data_retention', 'the read: AccessDeniedException'),
                                              ('put_account_data_retention', 'the put was refused (AccessDenied')])
def test_a_denied_read_or_put_is_tried_five_times_backing_off_then_recorded(denied, said):
    sleeps: list[float] = []
    client = FakeBedrock('inherit', denied=frozenset({denied}))
    answer = _run(client, _event(), sleeps)
    assert client.names().count(denied) == 5
    # (2, 4, 8, 16 s: 30 s of waits; no run limit given here, so every wait is made)
    assert sleeps == [2.0, 4.0, 8.0, 16.0]
    # (it says which call: the read or the put)
    assert said in answer['Data']['notice']


def test_a_denied_call_that_succeeds_on_a_retry_goes_on():
    client = FakeBedrock('inherit')
    answers = iter([Denied('get_account_data_retention')])
    original = client.get_account_data_retention

    def flaky(**kwargs: Any) -> dict[str, Any]:
        error = next(answers, None)
        if error is not None:
            raise error
        return original(**kwargs)

    client.get_account_data_retention = flaky   # type: ignore[method-assign]
    assert _data(_run(client, _event()))['mode'] == 'aws_review'


class Throttled(Exception):
    """botocore's ``ClientError`` shape for another refusal (not AccessDenied)."""

    def __init__(self) -> None:
        super().__init__('An error occurred (ThrottlingException)')
        self.response = {'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}


def _throttled(**_kwargs: Any) -> dict[str, Any]:
    raise Throttled


@pytest.mark.parametrize('broken', [{'denied': frozenset({'get_account_data_retention'})},
                                    {'operations': ['PutAccountDataRetention']}, {'mode': None},
                                    {'broken': frozenset({'get_account_data_retention'})}])
def test_switched_off_a_read_that_fails_records_unknown_and_never_fails_the_deploy(broken, caplog):
    client = FakeBedrock(**{'mode': 'inherit', **broken})
    with caplog.at_level('WARNING'):
        answer = _run(client, _event(set_mode='false'))
    assert _data(answer)['mode'] == 'unknown'
    assert _data(answer)['put'] == 'false'
    assert 'put_account_data_retention' not in client.names()
    assert 'Switched off, the mode could not be read' in caplog.text


def test_switched_off_a_denied_read_waits_with_the_injected_sleep():
    sleeps: list[float] = []
    _run(FakeBedrock('inherit', denied=frozenset({'get_account_data_retention'})), _event(set_mode='false'), sleeps)
    assert sleeps == [2.0, 4.0, 8.0, 16.0]


def _left_as_found(mode: str) -> str:
    return (f'Left as found: {mode}. Fable stays refused unless it is aws_review: set it yourself, then re-read '
            f'({resource.REREAD_HOW})')


def _not_accepted(status: str) -> str:
    return (f"Fable 5.2's model agreement was not accepted ({status}): accept it in the Bedrock console, then "
            're-read.')


def _accepted_pending(status: str) -> str:
    return f"Fable 5.2's model agreement accepted ({status}: it may take a few minutes); re-read to confirm."


def _may_have_been(why: str, step: str = 'the read-back') -> str:
    return f"Fable 5.2's model agreement may have been accepted ({step}: {why}); re-read to confirm."


class CreateRefused(FakeBedrock):
    """The agreement's create answered with an AWS error ``code`` (botocore's ``ClientError`` shape)."""

    def __init__(self, mode: str, code: str, **kwargs: Any) -> None:
        super().__init__(mode, **kwargs)
        self.code = code

    def create_foundation_model_agreement(self, **kwargs: Any) -> dict[str, Any]:
        self._call('create_foundation_model_agreement', kwargs)
        raise Coded(self.code, 'CreateFoundationModelAgreement')


class Coded(Exception):
    """botocore's ``ClientError`` shape for an answer with ``code`` (the handler reads ``response`` only)."""

    def __init__(self, code: str, operation: str) -> None:
        super().__init__(f'An error occurred ({code}) when calling the {operation} operation')
        self.response = {'Error': {'Code': code, 'Message': 'refused'}}


class ReadBackBroken(FakeBedrock):
    """The availability reads, the agreement is created and returns, and the read after it raises."""

    def get_foundation_model_availability(self, **kwargs: Any) -> dict[str, Any]:
        if self.agreed:
            self._call('get_foundation_model_availability', kwargs)
            raise RuntimeError('the read-back failed')
        return super().get_foundation_model_availability(**kwargs)


#: The notices of a run that finished (it set the mode or left it), switched on and off: what each says.
FINISHED: dict[str, tuple[Callable[[], FakeBedrock], str, str]] = {
    'set': (lambda: FakeBedrock('inherit'), 'true', NOTICE),
    'set, the agreement accepted and available': (
        lambda: FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'AVAILABLE')), 'true', NOTICE),
    'set, the agreement accepted, still pending': (
        lambda: FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'PENDING')), 'true',
        f'{NOTICE} {_accepted_pending("PENDING")}'),
    'set, the read-back after the create failed': (
        lambda: ReadBackBroken('inherit', agreement=('NOT_AVAILABLE', 'AVAILABLE')), 'true',
        f'{NOTICE} {_may_have_been("RuntimeError")}'),
    'left aws_review, the read-back after the create failed': (
        lambda: ReadBackBroken('aws_review', agreement=('NOT_AVAILABLE', 'AVAILABLE')), 'true',
        f'Left as found: aws_review; {_may_have_been("RuntimeError")}'),
    'left aws_review, the agreement accepted, still pending': (
        lambda: FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'PENDING')), 'true',
        f'Left as found: aws_review; {_accepted_pending("PENDING")}'),
    'set, the agreement create raised': (lambda: FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'AVAILABLE'),
                                                             broken=frozenset({'create_foundation_model_agreement'})),
                                         'true', f'{NOTICE} {_may_have_been("RuntimeError", "the create")}'),
    'set, the agreement create throttled': (
        lambda: CreateRefused('inherit', 'ThrottlingException', agreement=('NOT_AVAILABLE', 'AVAILABLE')), 'true',
        f'{NOTICE} {_may_have_been("ThrottlingException", "the create")}'),
    'set, the agreement create denied': (
        lambda: FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'AVAILABLE'),
                            denied=frozenset({'create_foundation_model_agreement'})), 'true',
        f'{NOTICE} {_not_accepted("UNAVAILABLE")}'),
    'set, the agreement create invalid': (
        lambda: CreateRefused('inherit', 'ValidationException', agreement=('NOT_AVAILABLE', 'AVAILABLE')), 'true',
        f'{NOTICE} {_not_accepted("UNAVAILABLE")}'),
    'set, the agreement offers failed': (
        lambda: FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'AVAILABLE'),
                            broken=frozenset({'list_foundation_model_agreement_offers'})), 'true',
        f'{NOTICE} {_not_accepted("UNAVAILABLE")}'),
    'left aws_review': (lambda: FakeBedrock('aws_review'), 'true', 'Left as found: aws_review.'),
    'left aws_review, the agreement accepted now': (
        lambda: FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'AVAILABLE')), 'true',
        "Left as found: aws_review; Fable 5.2's model agreement accepted."),
    'left aws_review, the agreement not accepted': (
        lambda: FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'NOT_AVAILABLE'), offers=[{}]), 'true',
        f'Left as found: aws_review; {_not_accepted("NOT_AVAILABLE")}'),
    'left none': (lambda: FakeBedrock('none'), 'true', _left_as_found('none')),
    'left an unknown mode': (lambda: FakeBedrock('a_mode_from_the_future'), 'true',
                             _left_as_found('a_mode_from_the_future')),
    'off, inherit': (lambda: FakeBedrock('inherit'), 'false', _left_as_found('inherit')),
    'off, aws_review': (lambda: FakeBedrock('aws_review'), 'false', 'Left as found: aws_review.'),
    'off, the read denied': (lambda: FakeBedrock('inherit', denied=frozenset({'get_account_data_retention'})),
                             'false', ('The read failed (AccessDeniedException); recorded as unknown. Fable stays '
                                       'refused.')),
}


@pytest.mark.parametrize('case', list(FINISHED))
def test_the_notice_follows_what_it_did(case):
    build, set_mode, notice = FINISHED[case]
    data = _run(build(), _event(set_mode=set_mode))['Data']
    assert data['notice'] == notice
    # (the same invariant as a failure's: a notice never says Fable runs where the record keeps it refused)
    assert ('stays refused' in data['notice']) is not retention_set(data['record'])


def test_an_agreement_create_the_time_check_stopped_was_not_sent_and_is_said_not_accepted():
    # (the run's time: plenty for the availability read and the offers, then under the floor before the create)
    left = iter([100.0, 100.0, 10.0])
    pace = resource.RunPace(lambda _seconds: None, lambda: next(left))
    client = FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'AVAILABLE'))
    step = resource.agreement_step(client, FABLE, True, pace)
    assert 'create_foundation_model_agreement' not in client.names()
    assert resource._notice(True, 'aws_review', NOTICE, *step) == f'{NOTICE} {_not_accepted("UNAVAILABLE")}'


def test_an_unknown_mode_is_warned_of_and_the_known_ones_are_named(caplog):
    assert resource.KNOWN_MODES == ('inherit', 'default', 'aws_review', 'none', 'provider_data_share')
    with caplog.at_level('WARNING'):
        _run(FakeBedrock('a_mode_from_the_future'), _event())
    assert "'a_mode_from_the_future' is not one this resource knows" in caplog.text
    caplog.clear()
    with caplog.at_level('WARNING'):
        _run(FakeBedrock('provider_data_share'), _event())
    assert 'not one this resource knows' not in caplog.text


def test_empty_offers_leave_the_agreement_unaccepted():
    client = FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'NOT_AVAILABLE'), offers=[])
    assert _data(_run(client, _event()))['agreement'] == 'NOT_AVAILABLE'
    assert 'create_foundation_model_agreement' not in client.names()


def test_the_functions_own_region_is_aws_region_by_default(monkeypatch):
    monkeypatch.setenv('AWS_REGION', 'eu-west-1')
    with pytest.raises(resource.RetentionRefused, match="region 'us-west-2' is not this function's own \\('eu-west-1'\\)"):
        resource.handler(_event(), None, client_factory=lambda _region: FakeBedrock('inherit'), sleep=lambda _s: None)
    monkeypatch.setenv('AWS_REGION', REGION)
    answer = resource.handler(_event(), None, client_factory=lambda _region: FakeBedrock('inherit'),
                              sleep=lambda _s: None)
    assert _data(answer)['mode'] == 'aws_review'


def _layer_lines() -> list[str]:
    """The layer's requirement lines (lambda/layers/bedrock-sdk-deps/requirements.txt), comments dropped."""
    from pathlib import Path

    layer = Path(__file__).resolve().parents[2] / 'layers' / 'bedrock-sdk-deps' / 'requirements.txt'
    return [line for line in layer.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')]


def _the_layers_botocore() -> None:
    """The model tests read the venv's botocore: they stand for the layer's only when it is the layer's pin."""
    import botocore

    pin = dict(line.split('==') for line in _layer_lines())['botocore']
    if botocore.__version__ != pin:
        pytest.skip(f"the venv's botocore {botocore.__version__} is not the layer's pin {pin}")


def test_the_venvs_botocore_bedrock_model_has_every_operation_the_handler_calls():
    import botocore.session

    _the_layers_botocore()
    names = set(botocore.session.get_session().get_service_model('bedrock').operation_names)
    assert set(resource.OPERATIONS) | set(OPERATIONS) <= names


def test_the_handler_drives_a_real_bedrock_client_through_botocores_stubber(monkeypatch):
    """Every request and answer checked against the venv's botocore model (no network: the Stubber answers)."""
    import boto3
    from botocore.stub import Stubber

    _the_layers_botocore()
    for name, value in (('AWS_ACCESS_KEY_ID', 'testing'), ('AWS_SECRET_ACCESS_KEY', 'testing'),
                        ('AWS_SESSION_TOKEN', 'testing')):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv('AWS_PROFILE', raising=False)
    client = boto3.client('bedrock', region_name=REGION)
    stub = Stubber(client)
    stub.add_response('get_account_data_retention', {'mode': 'inherit'}, {})
    stub.add_response('put_account_data_retention', {'mode': 'aws_review'}, {'mode': 'aws_review'})
    stub.add_response('get_account_data_retention', {'mode': 'aws_review'}, {})
    stub.add_response('get_foundation_model_availability', {
        'modelId': FABLE, 'agreementAvailability': {'status': 'NOT_AVAILABLE'}, 'authorizationStatus': 'AUTHORIZED',
        'entitlementAvailability': 'AVAILABLE', 'regionAvailability': 'AVAILABLE'}, {'modelId': FABLE})
    stub.add_response('list_foundation_model_agreement_offers', {
        'modelId': FABLE, 'offers': [{'offerToken': 'offer-token-1', 'termDetails': {
            'usageBasedPricingTerm': {'rateCard': []}, 'legalTerm': {}, 'supportTerm': {}}}]}, {'modelId': FABLE})
    stub.add_response('create_foundation_model_agreement', {'modelId': FABLE},
                      {'modelId': FABLE, 'offerToken': 'offer-token-1'})
    stub.add_response('get_foundation_model_availability', {
        'modelId': FABLE, 'agreementAvailability': {'status': 'PENDING'}, 'authorizationStatus': 'AUTHORIZED',
        'entitlementAvailability': 'AVAILABLE', 'regionAvailability': 'AVAILABLE'}, {'modelId': FABLE})
    with stub:
        answer = resource.handler(_event(), None, client_factory=lambda _region: client, sleep=lambda _s: None,
                                  function_region=REGION)
    stub.assert_no_pending_responses()
    assert _data(answer) == {'mode': 'aws_review', 'modeFound': 'inherit', 'put': 'true', 'agreement': 'PENDING'}


def test_the_put_helper_refuses_any_mode_but_aws_review_before_any_call():
    client = FakeBedrock('inherit')
    for mode in ('none', 'default', 'inherit', 'provider_data_share', 'AWS_REVIEW', ''):
        with pytest.raises(resource.RetentionRefused, match='puts only aws_review'):
            resource.put_mode(client, mode)
    assert client.calls == []
    resource.put_mode(client, 'aws_review')
    assert client.calls == [('put_account_data_retention', {'mode': 'aws_review'})]


def test_fables_agreement_is_accepted_only_when_not_available_and_read_back():
    client = FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'PENDING'))
    answer = _run(client, _event())
    assert client.names()[2:] == ['get_foundation_model_availability', 'list_foundation_model_agreement_offers',
                                  'create_foundation_model_agreement', 'get_foundation_model_availability']
    assert ('create_foundation_model_agreement', {'modelId': FABLE, 'offerToken': 'offer-token-1'}) in client.calls
    assert _data(answer)['agreement'] == 'PENDING'
    accepted = FakeBedrock('aws_review')
    _run(accepted, _event())
    assert 'create_foundation_model_agreement' not in accepted.names()


def test_an_offer_without_a_token_is_left_unaccepted_and_read_back():
    client = FakeBedrock('aws_review', agreement=('NOT_AVAILABLE', 'NOT_AVAILABLE'), offers=[{}])
    answer = _run(client, _event())
    assert 'create_foundation_model_agreement' not in client.names()
    assert _data(answer)['agreement'] == 'NOT_AVAILABLE'


@pytest.mark.parametrize('broken', ['list_foundation_model_agreement_offers', 'create_foundation_model_agreement',
                                    'get_foundation_model_availability'])
def test_a_failing_agreement_step_is_reported_never_a_failed_deploy(broken):
    client = FakeBedrock('inherit', agreement=('NOT_AVAILABLE', 'AVAILABLE'), broken=frozenset({broken}))
    answer = _run(client, _event())
    assert _data(answer) == {'mode': 'aws_review', 'modeFound': 'inherit', 'put': 'true', 'agreement': 'UNAVAILABLE'}


@pytest.mark.parametrize('missing', ['GetAccountDataRetention', 'PutAccountDataRetention'])
def test_an_sdk_without_a_retention_operation_is_recorded_pointing_at_the_layer(missing):
    client = FakeBedrock('inherit', operations=[op for op in OPERATIONS if op != missing])
    answer = _run(client, _event())
    assert answer['Data']['notice'] == (f'Not done (the SDK has no {missing}); recorded as unknown. Fable stays '
                                        'refused: ship a boto3 and botocore that know it '
                                        '(lambda/layers/bedrock-sdk-deps/README.md).')
    assert client.calls == []


@pytest.mark.parametrize(('properties', 'said'), [({'region': 'eu-west-1'}, "region 'eu-west-1'"),
                                                  ({'fableModelId': 'anthropic.claude-opus-5-5'}, 'fableModelId')])
def test_another_region_or_model_is_refused_before_any_call(properties, said):
    client = FakeBedrock('inherit')
    event = _event()
    event['ResourceProperties'].update(properties)
    with pytest.raises(resource.RetentionRefused, match=said):
        resource.handler(event, None, client_factory=lambda _region: client, sleep=lambda _s: None,
                         function_region=REGION)
    assert client.calls == []


def test_its_layer_pins_every_package_of_the_sdk_closure_exactly():
    import re

    lines = _layer_lines()
    assert all(re.fullmatch(r'[a-z0-9-]+==[0-9][0-9a-z.]*', line) for line in lines), lines
    closure = {'boto3', 'botocore', 's3transfer', 'jmespath', 'python-dateutil', 'six', 'urllib3'}
    assert {line.split('==')[0] for line in lines} == closure
    assert len(lines) == len(closure)
    pins = dict(line.split('==') for line in lines)
    # (a matched pair, and a botocore whose service model knows both retention operations)
    assert pins['boto3'] == pins['botocore']
    assert tuple(int(part) for part in pins['botocore'].split('.')) >= (1, 44, 13)
    # (the dev requirements pin the same pair, so the botocore-model tests run on the layer's model, never skip)
    from pathlib import Path

    dev = (Path(__file__).resolve().parents[3] / 'requirements-dev.txt').read_text(encoding='utf-8').splitlines()
    assert {f'boto3=={pins["boto3"]}', f'botocore=={pins["botocore"]}'} <= set(dev)


#: Why a put was refused, by its code.
CAUSES = {'AccessDeniedException': "the role's policy, an SCP or a permissions boundary denies it",
          'ValidationException': 'the region or account refused aws_review'}


R = resource.REREAD_HOW


def refused_notice(code: str, mode: str, refusal: str = '') -> str:
    """What the notice says (and readiness's fix) when a put was refused."""
    return (f'Not set: {refusal or f"the put was refused ({code})"}: {CAUSES[code]}; left as found: {mode}. Fable '
            'stays refused: set it yourself, then re-read; or deploy with -c engineeringFableRetention=false to stop '
            f'the attempt. {resource.REREAD_HOW}')


def outcome_unknown(why: str) -> str:
    """What is said of a put that was sent and whose failure does not show it took no effect."""
    return (f'Outcome unknown: the put of aws_review failed ({why}) and may have taken effect; recorded as unknown. '
            f'Fable stays refused until a re-read records aws_review: {R}')


class Invalid(Exception):
    """botocore's ``ClientError`` shape for a request refused as invalid (it took no effect)."""

    def __init__(self) -> None:
        super().__init__('An error occurred (ValidationException)')
        self.response = {'Error': {'Code': 'ValidationException', 'Message': 'no'}}


def _invalid(**_kwargs: Any) -> dict[str, Any]:
    raise Invalid


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
@pytest.mark.parametrize('lower', ['inherit', 'default'])
@pytest.mark.parametrize('code', ['AccessDeniedException', 'ValidationException'])
def test_a_refused_put_records_the_mode_found_and_its_code_and_never_fails(lower, code, request_type, caplog):
    # (a rollback is an Update; a Create behaves the same: a deploy never fails for an optional model)
    client = FakeBedrock(lower, denied=frozenset({'put_account_data_retention'}))
    if code == 'ValidationException':
        client.put_account_data_retention = _invalid   # type: ignore[method-assign]
    with caplog.at_level('WARNING'):
        answer = _run(client, _event(request_type))
    assert _data(answer) == {'mode': lower, 'modeFound': lower, 'put': 'false', 'agreement': resource.NOT_TRIED,
                             'putRefused': code}
    assert answer['Data']['notice'] == refused_notice(code, lower)
    # (the record the Agents API reads: the mode, and that its put was refused)
    assert answer['Data']['record'] == f'{lower};put-refused={code}'
    assert 'get_foundation_model_availability' not in client.names()
    assert f"the put was refused, so the mode found ({lower!r}) is recorded" in caplog.text


def test_the_record_is_the_mode_when_nothing_was_refused():
    assert _run(FakeBedrock('inherit'), _event())['Data']['record'] == 'aws_review'
    assert _run(FakeBedrock('none'), _event('Update', set_mode='false'))['Data']['record'] == 'none'


class Plain(OSError):
    """An error with no AWS code."""


def _plain(**_kwargs: Any) -> dict[str, Any]:
    raise Plain('connection reset')


def _not_done(why: str, mode: str) -> str:
    return f'Not done ({why}); recorded as {mode}. Fable stays refused: {R}'


def _set_then(read_back: str, why: str, mode: str) -> str:
    return f'aws_review was set; the read-back {read_back} ({why}); recorded as {mode}. Fable stays refused: {R}'


def _runs(why: str) -> str:
    return f'Not done ({why}); recorded as aws_review, as last read: Fable runs. {R}'


def _reads(*answers: str, denied_after: int | None = None) -> FakeBedrock:
    """A client whose reads answer ``answers`` in turn (then the last), denied from read ``denied_after`` on."""
    client = FakeBedrock(answers[0])
    original, left = client.get_account_data_retention, list(answers)

    def read(**kwargs: Any) -> dict[str, Any]:
        original(**kwargs)
        if denied_after is not None and client.names().count('get_account_data_retention') > denied_after:
            raise Denied('get_account_data_retention')
        return {'mode': left.pop(0) if len(left) > 1 else left[0]}

    client.get_account_data_retention = read   # type: ignore[method-assign]
    return client


def _client(mode: str | None, *, get: Callable[..., Any] | None = None, put: Callable[..., Any] | None = None,
            **fake: Any) -> FakeBedrock:
    client = FakeBedrock(mode, **fake)
    if get is not None:
        client.get_account_data_retention = get   # type: ignore[method-assign]
    if put is not None:
        client.put_account_data_retention = put   # type: ignore[method-assign]
    return client


#: Every failure after the property checks: the client (built from the run's clock, for the timed ones), what is
#: recorded, the Data's put and the notice. A Create and an Update answer the same.
FAILURES: dict[str, tuple[Callable[[RunClock], FakeBedrock], float, str, str, str]] = {
    'read denied': (lambda _c: FakeBedrock('inherit', denied=frozenset({'get_account_data_retention'})), 1e9,
                    'unknown', 'false', _not_done('the read: AccessDeniedException', 'unknown')),
    'read with no AWS code': (lambda _c: _client('inherit', get=_plain), 1e9, 'unknown', 'false',
                              _not_done('the read: Plain', 'unknown')),
    'read empty': (lambda _c: FakeBedrock(None), 1e9, 'unknown', 'false',
                   _not_done('the read: GetAccountDataRetention answered no mode', 'unknown')),
    'read not tried': (lambda _c: FakeBedrock('inherit'), 25.0, 'unknown', 'false',
                       _not_done('the read: 25 s of the run left', 'unknown')),
    'put throttled': (lambda _c: _client('inherit', put=_throttled), 1e9, 'unknown', 'unknown',
                      outcome_unknown('the put: ThrottlingException')),
    'put with no AWS code': (lambda _c: _client('inherit', put=_plain), 1e9, 'unknown', 'unknown',
                             outcome_unknown('the put: Plain')),
    'put not tried': (lambda c: SlowBedrock('inherit', c, 10.0), 35.0, 'unknown', 'false',
                      _not_done('the put was not tried: 25 s of the run left', 'unknown')),
    'put denied, not tried again': (
        lambda _c: FakeBedrock('inherit', denied=frozenset({'put_account_data_retention'})), 36.0,
        'inherit;put-refused=AccessDeniedException', 'false',
        refused_notice('AccessDeniedException', 'inherit',
                       'the put was denied (AccessDeniedException) and not tried again (30 s left)')),
    'read-back gave another mode': (lambda _c: FakeBedrock('default', read_backs=['default', 'default', 'default']),
                                    1e9, 'default', 'true',
                                    _set_then('gave default', 'not aws_review after 3 reads', 'default')),
    'read-back empty': (lambda _c: FakeBedrock('inherit', read_backs=[None]), 1e9, 'unknown', 'true',
                        _set_then('did not complete', 'GetAccountDataRetention answered no mode', 'unknown')),
    'read-back not tried': (lambda c: SlowBedrock('inherit', c, 10.0), 45.0, 'unknown', 'true',
                            _set_then('did not complete', '25 s of the run left', 'unknown')),
    'wait between read-backs stopped': (lambda _c: FakeBedrock('inherit', read_backs=['default']), 31.0, 'unknown',
                                        'true', _set_then('did not complete', '31 s of the run left', 'unknown')),
    'read-back moved': (lambda _c: _reads('provider_data_share', 'none'), 1e9, 'none', 'false',
                        _not_done('the read-back: not provider_data_share after 1 read', 'none')),
    'aws_review, then the read-back denied': (lambda _c: _reads('aws_review', denied_after=1), 1e9, 'aws_review',
                                              'false', _runs('the read-back: AccessDeniedException')),
    'none, then a read-back of aws_review': (lambda _c: _reads('none', 'aws_review'), 1e9, 'aws_review', 'false',
                                             _runs('the read-back: not none after 1 read')),
}


#: Each failure's mode found (``modeFound``): the first read's, ``unknown`` when it did not complete.
FOUND = {'read denied': 'unknown', 'read with no AWS code': 'unknown', 'read empty': 'unknown',
         'read not tried': 'unknown', 'put throttled': 'inherit', 'put with no AWS code': 'inherit',
         'put not tried': 'inherit', 'put denied, not tried again': 'inherit', 'read-back gave another mode': 'default',
         'read-back empty': 'inherit', 'read-back not tried': 'inherit', 'wait between read-backs stopped': 'inherit',
         'read-back moved': 'provider_data_share', 'aws_review, then the read-back denied': 'aws_review',
         'none, then a read-back of aws_review': 'none'}


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
@pytest.mark.parametrize('case', list(FAILURES))
def test_any_failure_after_the_property_checks_is_recorded_never_a_failed_deploy(case, request_type):
    build, seconds, recorded, put, notice = FAILURES[case]
    clock = RunClock(seconds)
    answer = _timed(build(clock), clock, request_type)
    mode, _, refused = recorded.partition(';put-refused=')
    assert answer['Data'] == {'mode': mode, 'modeFound': FOUND[case], 'put': put, 'agreement': resource.NOT_TRIED,
                              'notice': notice, 'record': recorded, **({'putRefused': refused} if refused else {})}


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
@pytest.mark.parametrize('case', list(FAILURES))
def test_a_failures_notice_says_fable_runs_exactly_when_the_record_lets_it(case, request_type):
    build, seconds, _, _, _ = FAILURES[case]
    clock = RunClock(seconds)
    data = _timed(build(clock), clock, request_type)['Data']
    assert ('Fable runs' in data['notice']) is retention_set(data['record'])
    assert ('stays refused' in data['notice']) is not retention_set(data['record'])


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
def test_a_client_that_cannot_be_built_is_recorded_unknown_never_a_failed_deploy(request_type):
    def broken(_region: str) -> FakeBedrock:
        raise Plain('no credentials')

    answer = _deployed(lambda: resource.handler(_event(request_type), None, client_factory=broken,
                                                sleep=lambda _s: None, function_region=REGION))
    assert answer['Data']['notice'] == _not_done('the client: Plain', 'unknown')
    assert (answer['Data']['mode'], answer['Data']['agreement']) == ('unknown', resource.NOT_TRIED)


def test_the_put_output_says_unknown_when_a_sent_puts_outcome_is_unknown():
    assert _run(_client('inherit', put=_throttled), _event())['Data']['put'] == 'unknown'


def test_the_bedrock_client_has_short_timeouts_and_standard_retries(monkeypatch):
    monkeypatch.delenv('AWS_PROFILE', raising=False)
    assert resource.CLIENT_CONFIG == {'connect_timeout': 3, 'read_timeout': 10,
                                      'retries': {'mode': 'standard', 'total_max_attempts': 2}}
    config = resource._bedrock(REGION).meta.config
    assert (config.connect_timeout, config.read_timeout, config.retries) == (
        3, 10, {'mode': 'standard', 'total_max_attempts': 2})


def test_the_worst_call_fits_under_the_runs_floor():
    config = resource.CLIENT_CONFIG
    tries = config['retries']['total_max_attempts']
    worst = tries * (config['connect_timeout'] + config['read_timeout']) + resource.BACKOFF_ALLOWANCE_SECONDS
    assert worst == resource.WORST_CALL_SECONDS
    assert worst < resource.MIN_LEFT_SECONDS
    # (the guard the module runs at import: below the floor passes; at it, or past it, is refused)
    floor = resource.MIN_LEFT_SECONDS
    resource.worst_call_fits(floor - 0.5, floor)
    for over in (floor, floor + 0.5):
        with pytest.raises(RuntimeError, match=re.escape(f'over the {floor} s floor')):
            resource.worst_call_fits(over, floor)


def _module_run(source: str) -> None:
    """``source`` run as the module is at import, in a namespace of its own (the imported module untouched)."""
    path = str(Path(resource.__file__))
    exec(compile(source, path, 'exec'), {'__name__': 'fable_retention_import_check', '__file__': path})  # noqa: S102


def test_the_module_refuses_at_import_a_client_whose_worst_call_reaches_the_floor():
    # (the module's own source, its read timeout raised until one call's worst time passes the floor)
    source = Path(resource.__file__).read_text(encoding='utf-8')
    slow = source.replace('_READ_TIMEOUT: Final = 10\n', '_READ_TIMEOUT: Final = 20\n', 1)
    assert slow != source
    _module_run(source)
    with pytest.raises(RuntimeError, match=re.escape(f'over the {resource.MIN_LEFT_SECONDS} s floor')):
        _module_run(slow)


class RunClock:
    """The Lambda context's remaining time, which each injected sleep spends (and, given ``per_call``, each call)."""

    def __init__(self, seconds: float) -> None:
        self.left = seconds
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.left -= seconds

    def get_remaining_time_in_millis(self) -> int:
        return int(self.left * 1000)


class SlowBedrock(FakeBedrock):
    """``FakeBedrock`` whose every call spends ``per_call`` seconds of ``clock``."""

    def __init__(self, mode: str, clock: RunClock, per_call: float) -> None:
        super().__init__(mode)
        self.clock, self.per_call = clock, per_call

    def _call(self, name: str, kwargs: dict[str, Any]) -> None:
        self.clock.left -= self.per_call
        super()._call(name, kwargs)


def _timed(client: FakeBedrock, clock: RunClock, request: str = 'Create') -> dict[str, Any]:
    """The handler on ``client``, ``clock`` its Lambda context and its sleep; never a failed deploy (``_deployed``)."""
    return _deployed(lambda: resource.handler(_event(request), clock, client_factory=lambda _region: client,
                                              sleep=clock.sleep, function_region=REGION))


def test_a_denied_call_stops_waiting_once_a_wait_would_leave_under_thirty_seconds_of_the_run():
    clock = RunClock(40.0)
    client = FakeBedrock('inherit', denied=frozenset({'get_account_data_retention'}))
    answer = _timed(client, clock)
    # (40 s: 2 then 4 s waited, leaving 34; the 8 s wait would leave 26, under 30: not made)
    assert clock.sleeps == [2.0, 4.0]
    assert client.names().count('get_account_data_retention') == 3
    assert answer['Data']['notice'] == _not_done('the read: AccessDeniedException', 'unknown')
    assert resource.MIN_LEFT_SECONDS == 30.0


class DriftingClock(RunClock):
    """A clock whose every wait takes a second more than asked (the run goes on while it waits)."""

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds + 1)


def test_a_denied_put_whose_next_try_would_cut_into_the_floor_is_recorded_as_refused():
    # (37 s: denied, a 2 s wait takes 3, leaving 34; denied, a 4 s wait takes 5, leaving 29: the third try not made)
    clock = DriftingClock(37.0)
    client = FakeBedrock('inherit', denied=frozenset({'put_account_data_retention'}))
    answer = _timed(client, clock)
    assert client.names().count('put_account_data_retention') == 2
    assert answer['Data']['record'] == 'inherit;put-refused=AccessDeniedException'
    assert answer['Data']['notice'] == refused_notice(
        'AccessDeniedException', 'inherit', 'the put was denied (AccessDeniedException) and not tried again (29 s left)')


def test_no_call_starts_under_thirty_seconds_of_the_run():
    # (45 s, each call 10: the read leaves 35, the put 25; the read-back is not tried)
    clock = RunClock(45.0)
    client = SlowBedrock('inherit', clock, 10.0)
    _timed(client, clock)
    assert client.names() == ['get_account_data_retention', 'put_account_data_retention']
    # (35 s: the read leaves 25, so the put is never sent)
    clock = RunClock(35.0)
    client = SlowBedrock('inherit', clock, 10.0)
    _timed(client, clock)
    assert client.names() == ['get_account_data_retention']


READ_BACK_NOT_TRIED = "reading back the account's Bedrock data retention (aws_review was set): not tried, 31 s of the run left"


@pytest.mark.parametrize(('put', 'said'), [(True, READ_BACK_NOT_TRIED), (False, '31 s of the run left')])
def test_a_read_back_wait_that_would_cut_into_the_floor_stops_saying_whether_aws_review_was_set(put, said):
    pace = resource.RunPace(lambda _s: None, lambda: 31.0)
    with pytest.raises(resource.RetentionRefused) as late:
        resource.read_back(FakeBedrock('default'), 'aws_review', 'default', 3, pace, put=put)
    assert str(late.value).startswith(said)


def test_the_known_modes_are_botocores_data_retention_modes():
    import botocore.session

    _the_layers_botocore()
    shape = botocore.session.get_session().get_service_model('bedrock').shape_for('DataRetentionMode')
    modes = set(getattr(shape, 'enum', ()))
    assert set(resource.KNOWN_MODES) == modes
    assert {*resource.LOWER, resource.AWS_REVIEW} <= modes


def test_an_unknown_request_or_switch_is_refused():
    with pytest.raises(resource.RetentionRefused, match='setMode'):
        _handled(FakeBedrock('aws_review'), _event(set_mode='yes'))
    with pytest.raises(resource.RetentionRefused, match='request type'):
        _handled(FakeBedrock('aws_review'), _event('Rollback'))
