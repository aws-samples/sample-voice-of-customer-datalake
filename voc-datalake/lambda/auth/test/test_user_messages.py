"""The app pool's CustomMessage trigger (auth/user_messages.py): who invited you, to what, and what to do."""
from __future__ import annotations

import pytest
from moto import mock_aws

from auth import user_messages
from shared.test.moto_tables import create_pk_sk_table


@pytest.fixture
def aggregates(monkeypatch):
    monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')
    monkeypatch.setenv('SIGN_IN_URL', 'https://voc.example.com/')
    monkeypatch.delenv('WORKSHOP', raising=False)
    monkeypatch.setenv('TEMP_PASSWORD_DAYS', '7')  # the stack always sets it (core-auth.ts)
    with mock_aws():
        table = create_pk_sk_table('aggregates')
        monkeypatch.setattr(user_messages, '_table', None)
        yield table
    monkeypatch.setattr(user_messages, '_table', None)


def _invitation(metadata=None, attributes=None):
    return {
        'triggerSource': 'CustomMessage_AdminCreateUser',
        'request': {
            'usernameParameter': '{username}', 'codeParameter': '{####}',
            'userAttributes': attributes or {'email': 'new@example.com'},
            'clientMetadata': metadata or {},
        },
        'response': {},
    }


def _send(event):
    response = user_messages.handler(event, None)['response']
    return response['emailSubject'], response['emailMessage']


def _set_brand(table, name):
    table.put_item(Item={**user_messages.BRAND_KEY, 'brand_name': name})


def test_names_the_brand_and_the_inviter_when_both_are_known(aggregates):
    _set_brand(aggregates, 'Acme')
    subject, message = _send(_invitation({'invited_by': 'Luca Perrozzi'}, {'given_name': 'Ana'}))
    assert subject == 'You are invited to the Acme VoC Analytics workspace'
    assert 'Hello Ana,' in message
    assert 'Luca Perrozzi invited you to the Acme VoC Analytics workspace running on AWS.' in message
    assert 'check with your VoC Analytics administrator' in message
    assert 'Acme VoC Analytics</p>' in message
    assert 'workshop' not in message.lower()


@pytest.mark.parametrize('brand', ['', 'Acme'])
def test_always_carries_both_placeholders_cognito_requires(aggregates, brand):
    # Without BOTH, Cognito silently sends the static userInvitation template instead.
    _set_brand(aggregates, brand)
    _, message = _send(_invitation())
    assert '{username}' in message
    assert '{####}' in message


@pytest.mark.usefixtures('aggregates')
def test_explains_what_voc_is():
    _, message = _send(_invitation())
    assert 'Voice of the Customer' in message


@pytest.mark.usefixtures('aggregates')
def test_points_a_workshop_participant_to_the_organizer_when_no_brand_is_set(monkeypatch):
    monkeypatch.setenv('WORKSHOP', 'true')
    subject, message = _send(_invitation())
    assert subject == 'You are invited to VoC Analytics for an AWS workshop'
    assert 'a VoC Analytics workspace running on AWS, set up for an AWS workshop' in message
    assert 'check with your workshop organizer' in message
    assert 'The workshop organizer created this account' in message


def test_a_configured_brand_wins_over_the_workshop_wording(aggregates, monkeypatch):
    monkeypatch.setenv('WORKSHOP', 'true')
    _set_brand(aggregates, 'Acme')
    subject, message = _send(_invitation())
    assert subject == 'You are invited to the Acme VoC Analytics workspace'
    assert 'workshop' not in message.lower()


@pytest.mark.usefixtures('aggregates')
def test_uses_neutral_wording_without_a_brand_outside_a_workshop():
    subject, message = _send(_invitation())
    assert subject == 'You are invited to VoC Analytics'
    assert 'You have been invited to a VoC Analytics workspace running on AWS.' in message
    assert 'check with your VoC Analytics administrator' in message
    assert 'workshop' not in message.lower()


def test_escapes_names_it_did_not_write(aggregates):
    _set_brand(aggregates, '<b>Acme</b>')
    _, message = _send(_invitation({'invited_by': '<script>x</script>'}, {'given_name': 'A&B'}))
    assert '<script>' not in message
    assert '<b>Acme</b>' not in message
    assert '&lt;script&gt;x&lt;/script&gt;' in message
    assert 'Hello A&amp;B,' in message


@pytest.mark.parametrize(('raw', 'clean'), [
    ('Ana\r\nBcc: x@evil', 'Ana Bcc: x@evil'),
    ('  Luca   Perrozzi ', 'Luca Perrozzi'),
    (None, ''),
    (42, ''),
])
def test_cleans_names_of_control_characters_and_extra_spaces(raw, clean):
    assert user_messages.clean_name(raw) == clean


def test_caps_long_names():
    assert len(user_messages.clean_name('x' * 500)) == user_messages.MAX_NAME_CHARS


@pytest.mark.usefixtures('aggregates')
def test_uses_neutral_wording_when_the_brand_cannot_be_read(monkeypatch):
    monkeypatch.setenv('AGGREGATES_TABLE', 'missing-table')
    monkeypatch.setattr(user_messages, '_table', None)
    subject, _ = _send(_invitation())
    assert subject == 'You are invited to VoC Analytics'


@pytest.mark.usefixtures('aggregates')
@pytest.mark.parametrize(('days', 'stated'), [(None, 'works for 7 days'), ('3', 'works for 3 days'),
                                              ('0', 'works for 7 days'), ('soon', 'works for 7 days')])
def test_states_how_long_the_temporary_password_works(monkeypatch, days, stated):
    if days is None:
        monkeypatch.delenv('TEMP_PASSWORD_DAYS')  # unset must still send the invitation, with Cognito's 7
    else:
        monkeypatch.setenv('TEMP_PASSWORD_DAYS', days)
    _, message = _send(_invitation())
    assert stated in message


@pytest.mark.usefixtures('aggregates')
def test_links_the_sign_in_page_without_a_trailing_slash():
    _, message = _send(_invitation())
    assert '<a href="https://voc.example.com"' in message


@pytest.mark.usefixtures('aggregates')
@pytest.mark.parametrize(('source', 'subject'), [
    ('CustomMessage_ForgotPassword', 'VoC Analytics - Reset your password'),
    ('CustomMessage_ResendCode', 'VoC Analytics - Your verification code'),
])
def test_keeps_the_reset_and_resend_emails(source, subject):
    event = {'triggerSource': source, 'request': {'codeParameter': '{####}'}, 'response': {}}
    sent_subject, message = _send(event)
    assert sent_subject == subject
    assert '{####}' in message


@pytest.mark.usefixtures('aggregates')
def test_leaves_other_messages_to_cognito():
    event = {'triggerSource': 'CustomMessage_UpdateUserAttribute', 'request': {}, 'response': {}}
    assert user_messages.handler(event, None)['response'] == {}


def _set_colors(table, colors):
    table.put_item(Item={**user_messages.DESIGN_SYSTEM_KEY, 'tokens': {'colors': colors}})


def test_uses_the_design_system_primary_colour_like_prototypes_do(aggregates):
    _set_colors(aggregates, [{'name': 'surface', 'value': '#FAFAFA'}, {'name': 'primary', 'value': '#BE123C'}])
    _, message = _send(_invitation())
    assert 'background: #be123c;' in message
    assert 'style="color: #be123c;"' in message
    assert '#4c51bf' not in message


@pytest.mark.parametrize(('accent', 'ink'), [
    pytest.param('#be123c', '#be123c', id='dark-rose-readable'),
    pytest.param('#4c51bf', '#4c51bf', id='default-indigo-readable'),
    pytest.param('#e11d48', '#111111', id='rose-just-under-aa'),
    pytest.param('#fde047', '#111111', id='yellow'),
    pytest.param('#0ea5e9', '#111111', id='sky'),
])
def test_link_and_password_use_the_accent_only_when_readable_on_the_body(accent, ink):
    assert user_messages.ink(accent) == ink


def test_a_light_accent_keeps_the_link_and_password_dark(aggregates):
    _set_colors(aggregates, [{'name': 'primary', 'value': '#fde047'}])
    _, message = _send(_invitation())
    assert 'style="color: #111111;"' in message
    assert 'color: #fde047' not in message


def test_contrast_follows_wcag():
    assert round(user_messages.contrast('#ffffff', '#000000'), 1) == 21.0
    assert user_messages.contrast('#4c51bf', '#4c51bf') == 1.0


@pytest.mark.usefixtures('aggregates')
def test_keeps_the_app_indigo_without_a_design_system():
    _, message = _send(_invitation())
    assert f'background: {user_messages.DEFAULT_ACCENT};' in message


@pytest.mark.parametrize(('colors', 'accent'), [
    pytest.param([{'name': 'brand-500', 'value': '#0EA5E9'}], '#0ea5e9', id='prefixed-name'),
    pytest.param([{'name': 'ink', 'value': '#222'}, {'name': 'paper', 'value': '#fff'}], '#222', id='first-usable'),
    pytest.param([{'name': 'primary', 'value': 'rgb(1,2,3)'}, {'name': 'x', 'value': '#123456'}], '#123456',
                 id='non-hex-skipped'),
    pytest.param([{'name': 'primary', 'value': '#fff;background:url(x)'}], user_messages.DEFAULT_ACCENT,
                 id='css-injection-refused'),
    pytest.param('not a list', user_messages.DEFAULT_ACCENT, id='malformed'),
    pytest.param([], user_messages.DEFAULT_ACCENT, id='empty'),
])
def test_picks_only_a_plain_hex_accent(colors, accent):
    assert user_messages.pick_accent(colors) == accent


@pytest.mark.parametrize(('background', 'text'), [
    ('#4c51bf', '#ffffff'), ('#e11d48', '#ffffff'), ('#111111', '#ffffff'),
    ('#fde047', '#111111'), ('#ffffff', '#111111'), ('#fff', '#111111'),
])
def test_header_text_stays_readable_on_the_accent(background, text):
    assert user_messages.text_on(background) == text


def test_a_light_accent_gets_dark_header_text(aggregates):
    _set_colors(aggregates, [{'name': 'primary', 'value': '#fde047'}])
    _, message = _send(_invitation())
    assert 'color: #111111; margin: 0; font-size: 22px;' in message


@pytest.mark.parametrize('bad', ['#fff;background:url(x)', 'red', '', 'rgb(1,2,3)', None])
def test_only_a_plain_hex_accent_reaches_the_styles(bad):
    _, message = user_messages.invitation_message(
        audience=user_messages.Audience(brand='', workshop=False), inviter='', given_name='',
        sign_in_url='https://voc.example.com', username_parameter='{username}', code_parameter='{####}',
        valid_days=7, accent=bad)
    assert f'background: {user_messages.DEFAULT_ACCENT};' in message
    assert f'color: {bad};' not in message


LOGO_KEY = 'company-context/design/logo_0123456789ab.png'


def test_shows_the_uploaded_logo_through_a_signed_link_valid_as_long_as_the_invitation(aggregates, monkeypatch):
    aggregates.put_item(Item={**user_messages.DESIGN_SYSTEM_KEY, 'logo_s3_key': LOGO_KEY})
    _set_brand(aggregates, 'Acme')
    calls = []

    def fake_sign(key, site, days, *, workspace_id=None):
        calls.append((key, site, days, workspace_id))
        return 'https://voc.example.com/' + key + '?Expires=1&Signature=a~b&Key-Pair-Id=K'
    monkeypatch.setattr(user_messages.logo_signing, 'signed_logo_url', fake_sign)
    _, message = _send(_invitation())
    assert calls == [(LOGO_KEY, 'https://voc.example.com', 7, None)]
    assert f'<img src="https://voc.example.com/{LOGO_KEY}?Expires=1&amp;Signature=a~b&amp;Key-Pair-Id=K"' in message
    assert 'alt="Acme logo"' in message


@pytest.mark.usefixtures('aggregates')
def test_sends_no_image_when_the_logo_cannot_be_signed(monkeypatch):
    monkeypatch.setattr(user_messages.logo_signing, 'signed_logo_url', lambda *_, **__: None)
    _, message = _send(_invitation())
    assert '<img' not in message


def test_the_invitation_stays_under_cognitos_message_cap(aggregates, monkeypatch):
    # Cognito refuses (falls back to the static template for) a message over 20,000 characters.
    _set_brand(aggregates, 'B' * 200)
    aggregates.put_item(Item={**user_messages.DESIGN_SYSTEM_KEY, 'logo_s3_key': LOGO_KEY,
                              'tokens': {'colors': [{'name': 'primary', 'value': '#123456'}]}})
    monkeypatch.setattr(user_messages.logo_signing, 'signed_logo_url', lambda *_, **__: 'https://x/' + 'q' * 700)
    _, message = _send(_invitation({'invited_by': 'I' * 500}, {'given_name': 'G' * 500}))
    assert len(message) < 20_000


def test_the_settings_table_is_built_with_the_short_timeouts(monkeypatch):
    built = []

    class FakeResource:
        def Table(self, name):
            return name

    def fake_resource(service, **kwargs):
        built.append((service, kwargs))
        return FakeResource()
    monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')
    monkeypatch.setattr(user_messages, '_table', None)
    monkeypatch.setattr(user_messages.boto3, 'resource', fake_resource)
    assert user_messages._aggregates_table() == 'aggregates'
    assert built == [('dynamodb', {'config': user_messages.logo_signing.AWS_CALL_CONFIG})]


# ── Inside a workspace (8.00.00): its own brand, design system and logo, never the deployment's (TENETS.md D8) ──

WS = 'ws_01HZY3K8QW2V7T9N4B6M5C1D0E'
WS_LOGO_KEY = f'ws/{WS}/{LOGO_KEY}'


def _workspace_invitation(**extra):
    return _invitation({'invited_by': 'Dana Admin', 'workspace_id': WS, 'workspace_name': 'Example Air EU', **extra})


def test_a_workspace_invitation_names_the_workspaces_own_brand(aggregates):
    _set_brand(aggregates, 'Deployment Co')
    aggregates.put_item(Item={**user_messages.settings_key('brand', WS), 'brand_name': 'Example Air'})
    subject, message = _send(_workspace_invitation())
    assert subject == 'You are invited to the Example Air VoC Analytics workspace'
    assert 'Dana Admin invited you to the Example Air VoC Analytics workspace' in message
    assert 'Deployment Co' not in message


def test_a_workspace_without_a_brand_is_named_never_given_the_deployments_brand(aggregates):
    _set_brand(aggregates, 'Deployment Co')
    subject, message = _send(_workspace_invitation())
    assert subject == 'You are invited to the Example Air EU VoC Analytics workspace'
    assert 'Deployment Co' not in message


def test_a_workspace_invitation_takes_the_workspaces_accent_and_logo(aggregates, monkeypatch):
    aggregates.put_item(Item={**user_messages.DESIGN_SYSTEM_KEY, 'logo_s3_key': LOGO_KEY,
                              'tokens': {'colors': [{'name': 'primary', 'value': '#123456'}]}})
    aggregates.put_item(Item={**user_messages.settings_key('design_system', WS), 'logo_s3_key': WS_LOGO_KEY,
                              'tokens': {'colors': [{'name': 'primary', 'value': '#be123c'}]}})
    calls = []

    def fake_sign(key, *_args, workspace_id=None):
        calls.append((key, workspace_id))
        return 'https://voc.example.com/' + key
    monkeypatch.setattr(user_messages.logo_signing, 'signed_logo_url', fake_sign)
    _, message = _send(_workspace_invitation())
    assert calls == [(WS_LOGO_KEY, WS)]
    assert 'background: #be123c;' in message
    assert '#123456' not in message


def test_a_workspace_without_a_design_system_keeps_the_apps_colour_and_no_logo(aggregates, monkeypatch):
    aggregates.put_item(Item={**user_messages.DESIGN_SYSTEM_KEY, 'logo_s3_key': LOGO_KEY,
                              'tokens': {'colors': [{'name': 'primary', 'value': '#123456'}]}})
    calls = []
    monkeypatch.setattr(user_messages.logo_signing, 'signed_logo_url',
                        lambda key, *_, workspace_id=None: calls.append((key, workspace_id)))
    _, message = _send(_workspace_invitation())
    assert calls == [(None, WS)]
    assert f'background: {user_messages.DEFAULT_ACCENT};' in message


@pytest.mark.parametrize('value', ['ws_*', 'WS#x', '', 42, None, 'ws_01HZY3K8QW2V7T9N4B6M5C1D0'])
def test_a_malformed_workspace_id_is_the_deployments_invitation(value):
    assert user_messages.workspace_id_of({'workspace_id': value}) is None


@pytest.mark.usefixtures('aggregates')
def test_reads_each_row_for_its_named_attributes_only(monkeypatch):
    # The role may read only these attributes (lib/stacks/core-auth-messages.ts): a whole-row read is refused.
    seen = []
    real = user_messages._aggregates_table()

    class Recording:
        def get_item(self, **kwargs):
            seen.append(kwargs)
            return real.get_item(**kwargs)
    monkeypatch.setattr(user_messages, '_table', Recording())
    _send(_workspace_invitation())
    assert [sorted(c['ExpressionAttributeNames'].values()) for c in seen] == [
        ['logo_s3_key', 'tokens'], ['brand_name']]
    assert [c['Key']['pk'] for c in seen] == [f'WS#{WS}#SETTINGS#design_system', f'WS#{WS}#SETTINGS#brand']
