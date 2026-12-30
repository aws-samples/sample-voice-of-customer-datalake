"""The app user pool's CustomMessage trigger: invitation, password-reset and verification-code emails.

The invitation (``CustomMessage_AdminCreateUser``) is what a new team member reads first, often before
anyone has told them what "VoC" is, so it says who invited them, to which workspace, what the product is,
and what to do if they did not expect it. It names:

- the company (Administration → Brand, ``SETTINGS#brand`` / ``config`` → ``brand_name`` in the aggregates
  table), when an admin has set one, and the colour prototypes use (Company → Design system, the
  ``primary``/``brand``/``accent`` hex colour token) for the header, and for the link and the password when it
  is readable on the light body (WCAG AA; otherwise they are near-black);
- inside a workspace (8.00.00: ``ClientMetadata.workspace_id`` and ``workspace_name``, passed by the members route,
  shared/workspace_members.py), the workspace's own rows instead (``WS#{ws}#SETTINGS#brand`` and
  ``WS#{ws}#SETTINGS#design_system``, its logo under ``ws/{ws}/``), its name when it set no brand, and never the
  deployment's rows (TENETS.md D8: a workspace without a brand gets the neutral wording, not another scope's);
- otherwise, on a workshop deployment (``-c workshop=true``, set by ``npm run generate:workshop-artifacts``),
  the AWS workshop and its organizer;
- the inviter, passed by ``api/users_handler.py`` and the members route as ``ClientMetadata.invited_by`` (absent
  when a user is created another way, e.g. in the Cognito console).

Cognito sends the static ``userInvitation`` template (lib/stacks/core-auth.ts) instead of this message,
silently, unless the message contains BOTH ``request.usernameParameter`` and ``request.codeParameter``;
``invitation_message`` therefore always carries both (the username is a random id, shown as a support
reference). Every value that does not come from the deployment itself is HTML-escaped.

Reads only, and never raises for the brand, design-system or logo lookups: an unreadable value means the
neutral wording, the app's colour, no logo. The logo is a CloudFront-signed link valid as long as the temporary
password (auth/logo_signing.py): Cognito caps the message at 20,000 characters, so no inline image.
Stdlib + the runtime's boto3 (+ cryptography from the signing-deps layer, for the logo); lib/stacks/core-auth.ts
ships this file and auth/logo_signing.py. It logs with the
stdlib ``logging`` module rather than Powertools on purpose: Powertools is a layer this bundle does not carry
(the board triggers, auth/board_triggers.py, do the same).
"""
from __future__ import annotations

import html
import logging
import os
import re
from dataclasses import dataclass
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from auth import logo_signing

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


#: The design-system row's attribute holding the uploaded logo's object key (shared/company_logo.py LOGO_KEY_ATTR).
LOGO_KEY_ATTR = 'logo_s3_key'

#: The brand row's kind (``SETTINGS#brand``, a workspace's ``WS#{ws}#SETTINGS#brand``; shared/workspace_settings.py).
BRAND_KIND = 'brand'
#: The design system (Company → Design system, shared/company_context.py DESIGN_SYSTEM_PK): its colour tokens give
#: the invitation the same accent colour prototypes are built with.
DESIGN_SYSTEM_KIND = 'design_system'
BRAND_KEY = {'pk': 'SETTINGS#brand', 'sk': 'config'}
DESIGN_SYSTEM_KEY = {'pk': 'SETTINGS#design_system', 'sk': 'config'}
#: The attributes each read asks for (the role may read no other: lib/stacks/core-auth.ts INVITATION_READ_ATTRIBUTES).
BRAND_ATTRIBUTES = ('brand_name',)
DESIGN_SYSTEM_ATTRIBUTES = ('tokens', LOGO_KEY_ATTR)
#: Colour token names, in order of preference, that name the accent; otherwise the first usable colour wins.
ACCENT_TOKEN_NAMES = ('primary', 'brand', 'accent')
#: The accent without a design system: the app's own indigo.
DEFAULT_ACCENT = '#4c51bf'
#: Only a plain hex colour goes into the email's inline styles (rgb()/hsl()/keywords are skipped, never echoed).
_HEX_COLOR = re.compile(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})')
#: Longest brand or inviter name printed; anything longer is cut (an email subject has to stay readable).
MAX_NAME_CHARS = 80
#: Cognito's own default lifetime of a temporary password, stated when TEMP_PASSWORD_DAYS is unusable.
COGNITO_DEFAULT_TEMP_PASSWORD_DAYS = 7
_CONTROL_CHARS = re.compile(r'[\x00-\x1f\x7f]')

#: The trigger sources this module writes (the reset one is Cognito's "forgot password" flow).
INVITATION_SOURCE = 'CustomMessage_AdminCreateUser'
RESET_SOURCE = 'CustomMessage_ForgotPassword'
RESEND_CODE_SOURCE = 'CustomMessage_ResendCode'

PRODUCT_SUMMARY = (
    'VoC (Voice of the Customer) Analytics brings your customers\u2019 feedback together, from online '
    'reviews, feedback forms and imports, and helps your team understand it with AI: what customers '
    'talk about, what is going wrong, and what to build next.'
)

_table = None


@dataclass(frozen=True)
class Audience:
    """Who the invitation speaks for: the company, an AWS workshop, or neither."""

    brand: str
    workshop: bool

    @property
    def workspace(self) -> str:
        if self.brand:
            return f'the {self.brand} VoC Analytics workspace running on AWS'
        if self.workshop:
            return 'a VoC Analytics workspace running on AWS, set up for an AWS workshop'
        return 'a VoC Analytics workspace running on AWS'

    @property
    def subject(self) -> str:
        if self.brand:
            return f'You are invited to the {self.brand} VoC Analytics workspace'
        if self.workshop:
            return 'You are invited to VoC Analytics for an AWS workshop'
        return 'You are invited to VoC Analytics'

    @property
    def contact(self) -> str:
        if self.brand or not self.workshop:
            return 'your VoC Analytics administrator'
        return 'your workshop organizer'

    @property
    def signature(self) -> str:
        return f'{self.brand} VoC Analytics' if self.brand else 'VoC Analytics'


def clean_name(value: Any) -> str:
    """A display name safe to print: a trimmed string without control characters, at most MAX_NAME_CHARS."""
    if not isinstance(value, str):
        return ''
    text = ' '.join(_CONTROL_CHARS.sub(' ', value).split())
    return text[:MAX_NAME_CHARS].rstrip()


def _aggregates_table():
    global _table
    if _table is None:
        _table = boto3.resource('dynamodb', config=logo_signing.AWS_CALL_CONFIG).Table(os.environ['AGGREGATES_TABLE'])
    return _table


def workspace_id_of(metadata: Any) -> str | None:
    """The invitation's workspace (``ClientMetadata.workspace_id``) when it is a workspace id, else None (the
    deployment's invitation). Set only by the members route, through AdminCreateUser: nobody else can pass it."""
    value = metadata.get('workspace_id') if isinstance(metadata, dict) else None
    return value if isinstance(value, str) and logo_signing.WORKSPACE_ID.fullmatch(value) else None


def settings_key(kind: str, workspace_id: str | None) -> dict:
    """The deployment's row of ``kind``, or the workspace's own (never the other's)."""
    if workspace_id is None:
        return dict(BRAND_KEY if kind == BRAND_KIND else DESIGN_SYSTEM_KEY)
    return {'pk': f'WS#{workspace_id}#SETTINGS#{kind}', 'sk': 'config'}


def _read_settings(key: dict, attributes: tuple[str, ...], what: str) -> dict:
    """``attributes`` of one settings row from the aggregates table, or {} when it is missing or cannot be read
    (never raises)."""
    names = {f'#a{i}': name for i, name in enumerate(attributes)}
    try:
        return _aggregates_table().get_item(Key=key, ProjectionExpression=', '.join(names),
                                            ExpressionAttributeNames=names).get('Item') or {}
    except (BotoCoreError, ClientError, KeyError) as error:
        logger.warning('%s lookup failed, using the default: %s', what, type(error).__name__)
        return {}


def brand_name(workspace_id: str | None = None) -> str:
    """The configured brand name of the scope, or '' when none is set or it cannot be read."""
    item = _read_settings(settings_key(BRAND_KIND, workspace_id), BRAND_ATTRIBUTES, 'Brand')
    return clean_name(item.get('brand_name'))


def pick_accent(colors: Any) -> str:
    """The accent among design-system colour tokens: the first hex colour named primary/brand/accent,
    else the first hex colour, else DEFAULT_ACCENT. Anything but a plain hex value is ignored."""
    entries = [c for c in colors if isinstance(c, dict)] if isinstance(colors, list) else []
    usable = [(str(c.get('name', '')).strip().lower(), str(c.get('value', '')).strip()) for c in entries]
    usable = [(name, value) for name, value in usable if _HEX_COLOR.fullmatch(value)]
    for wanted in ACCENT_TOKEN_NAMES:
        for name, value in usable:
            if name == wanted or name.startswith(f'{wanted}-'):
                return value.lower()
    return usable[0][1].lower() if usable else DEFAULT_ACCENT


def design_system(workspace_id: str | None = None) -> dict:
    """The scope's design-system row (tokens, the uploaded logo's key), or {} when missing or unreadable."""
    return _read_settings(settings_key(DESIGN_SYSTEM_KIND, workspace_id), DESIGN_SYSTEM_ATTRIBUTES, 'Design system')


def accent_color(design: dict) -> str:
    """The invitation's accent: the design system's (as prototypes use it), or the app's own indigo."""
    tokens = design.get('tokens')
    return pick_accent(tokens.get('colors') if isinstance(tokens, dict) else None)


def logo_url(design: dict, sign_in_url: str, valid_days: int, workspace_id: str | None = None) -> str | None:
    """A signed link to the scope's uploaded company logo, valid as long as the temporary password; None without
    one (or for a key of another scope)."""
    return logo_signing.signed_logo_url(design.get(LOGO_KEY_ATTR), sign_in_url, valid_days, workspace_id=workspace_id)


def _luminance(color: str) -> float:
    """WCAG relative luminance of a ``#rgb`` / ``#rrggbb`` colour; anything else counts as DEFAULT_ACCENT."""
    if not _HEX_COLOR.fullmatch(color):
        color = DEFAULT_ACCENT
    hex_digits = color.lstrip('#')
    if len(hex_digits) == 3:
        hex_digits = ''.join(ch * 2 for ch in hex_digits)

    def channel(pair: str) -> float:
        value = int(pair, 16) / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(hex_digits[i:i + 2]) for i in (0, 2, 4))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """WCAG contrast ratio of two hex colours (1 to 21)."""
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


#: The email body's background (``_page``): the colour the link and the password are read against.
BODY_BACKGROUND = '#f9f9f9'
#: Dark text, used where the accent would be too light to read.
DARK_TEXT = '#111111'
#: WCAG AA for normal text.
MIN_TEXT_CONTRAST = 4.5


def text_on(background: str) -> str:
    """White or near-black, whichever reads better on a hex ``background``."""
    return '#ffffff' if contrast('#ffffff', background) >= contrast(DARK_TEXT, background) else DARK_TEXT


def ink(accent: str) -> str:
    """The colour for the link and the password: the accent when it is readable on the body, else dark text."""
    return accent if contrast(accent, BODY_BACKGROUND) >= MIN_TEXT_CONTRAST else DARK_TEXT


def _workshop() -> bool:
    return os.environ.get('WORKSHOP', '').strip().lower() == 'true'


def _sign_in_url() -> str:
    return os.environ.get('SIGN_IN_URL', '').rstrip('/')


def safe_accent(color: object) -> str:
    """``color`` when it is a plain hex colour, else DEFAULT_ACCENT: nothing else ever reaches an inline style."""
    return color if isinstance(color, str) and _HEX_COLOR.fullmatch(color) else DEFAULT_ACCENT


def _page(title: str, body: str, accent: str = DEFAULT_ACCENT, logo: str = '') -> str:
    """The shared frame: a solid header in ``accent`` with readable text (no gradient: some clients drop it),
    and ``logo`` (a ready ``<img>`` tag) above the title when there is one."""
    accent = safe_accent(accent)
    return f"""<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto;">
  <div style="background: {accent}; padding: 24px 30px;">{logo}
    <h1 style="color: {text_on(accent)}; margin: 0; font-size: 22px;">{title}</h1>
  </div>
  <div style="padding: 30px; background: {BODY_BACKGROUND};">
{body}
  </div>
</body>
</html>"""


def _logo_tag(url: str | None, brand: str) -> str:
    """The header's logo: a white plate keeps any logo legible on any accent; '' without a URL."""
    if not url:
        return ''
    alt = html.escape(f'{brand} logo' if brand else 'Company logo')
    return (f'\n    <div style="display: inline-block; background: #ffffff; border-radius: 6px; padding: 6px 10px; '
            f'margin-bottom: 14px;"><img src="{html.escape(url)}" alt="{alt}" height="36" '
            f'style="display: block; height: 36px; max-width: 220px; border: 0;"></div>')


def invitation_message(*, audience: Audience, inviter: str, given_name: str, sign_in_url: str,
                       username_parameter: str, code_parameter: str, valid_days: int,
                       accent: str | None = DEFAULT_ACCENT, logo: str | None = None) -> tuple[str, str]:
    """(subject, html) for an invitation. ``inviter``, ``given_name`` and ``audience.brand`` are caller data,
    passed unescaped (escaped here); the rest of ``audience`` is fixed wording;
    ``accent`` is re-checked (``safe_accent``): only a plain hex colour reaches the styles; ``logo`` is a signed
    URL or None."""
    accent = safe_accent(accent)
    workspace = html.escape(audience.workspace)
    who = f'{html.escape(inviter)} invited you to {workspace}' if inviter else f'You have been invited to {workspace}'
    greeting = f'Hello {html.escape(given_name)},' if given_name else 'Hello,'
    workshop_note = (
        '\n    <p>The workshop organizer created this account for you before the session, '
        'so you can sign in as soon as it starts.</p>'
        if audience.workshop and not audience.brand else ''
    )
    url = html.escape(sign_in_url)
    text_color = ink(accent)  # the accent on the light body only when readable (WCAG AA)
    body = f"""    <p>{greeting}</p>
    <p>{who}.</p>
    <p>{html.escape(PRODUCT_SUMMARY)}</p>{workshop_note}
    <p><strong>To sign in:</strong></p>
    <ol>
      <li>Open <a href="{url}" style="color: {text_color};">{url}</a></li>
      <li>Sign in with this email address and the temporary password below:
        <div style="font-family: monospace; font-size: 18px; font-weight: bold; color: {text_color}; margin: 8px 0;">{code_parameter}</div>
      </li>
      <li>Choose your own password when asked. The temporary one works for {valid_days} days.</li>
    </ol>
    <p>If you were not expecting this invitation, check with {html.escape(audience.contact)} before signing in, or ignore this email. Nobody from VoC Analytics will ask you for your password by email or phone.</p>
    <p style="color: #666; font-size: 12px;">Support reference: {username_parameter}</p>
    <p style="margin-top: 24px;">{html.escape(audience.signature)}</p>"""
    return audience.subject, _page('Welcome to VoC Analytics', body, accent, _logo_tag(logo, audience.brand))


def _forgot_password_message(code_parameter: str, sign_in_url: str) -> tuple[str, str]:
    body = f"""    <p>We received a request to reset your password for VoC Analytics.</p>
    <div style="background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin: 20px 0; text-align: center;">
      <p style="margin: 0 0 10px 0; color: #666;">Your password reset code:</p>
      <p style="font-family: monospace; font-size: 24px; font-weight: bold; color: #4c51bf; margin: 0;">{code_parameter}</p>
    </div>
    <p style="color: #666; font-size: 14px;">If you did not request this, please ignore this email.</p>
    <p style="text-align: center; margin-top: 20px;"><a href="{html.escape(sign_in_url)}" style="color: #4c51bf;">Go to VoC Analytics</a></p>"""
    return 'VoC Analytics - Reset your password', _page('Password Reset', body)


def _resend_code_message(code_parameter: str, sign_in_url: str) -> tuple[str, str]:
    body = f"""    <p>Here is your verification code for VoC Analytics.</p>
    <div style="background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin: 20px 0; text-align: center;">
      <p style="margin: 0 0 10px 0; color: #666;">Your verification code:</p>
      <p style="font-family: monospace; font-size: 24px; font-weight: bold; color: #4c51bf; margin: 0;">{code_parameter}</p>
    </div>
    <p style="text-align: center; margin-top: 20px;"><a href="{html.escape(sign_in_url)}" style="color: #4c51bf;">Go to VoC Analytics</a></p>"""
    return 'VoC Analytics - Your verification code', _page('Verification Code', body)


def _valid_days() -> int:
    # The stack always sets it (core-auth.ts TEMPORARY_PASSWORD_DAYS). Missing or unparsable keeps Cognito's 7:
    # raising here would fail the whole invitation, not just its wording.
    raw = os.environ.get('TEMP_PASSWORD_DAYS', '').strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else COGNITO_DEFAULT_TEMP_PASSWORD_DAYS


def handler(event: dict, context: Any) -> dict:
    source = event.get('triggerSource', '')
    request = event.get('request') or {}
    code_parameter = request.get('codeParameter') or '{####}'
    sign_in_url = _sign_in_url()

    if source == INVITATION_SOURCE:
        attributes = request.get('userAttributes') or {}
        metadata = request.get('clientMetadata') or {}
        workspace_id = workspace_id_of(metadata)
        design = design_system(workspace_id)
        valid_days = _valid_days()
        # Inside a workspace: its brand, else its name (never the deployment's brand, D8).
        brand = brand_name(workspace_id) or (clean_name(metadata.get('workspace_name')) if workspace_id else '')
        subject, message = invitation_message(
            audience=Audience(brand=brand, workshop=_workshop()),
            inviter=clean_name(metadata.get('invited_by')),
            given_name=clean_name(attributes.get('given_name')),
            sign_in_url=sign_in_url,
            username_parameter=request.get('usernameParameter') or '{username}',
            code_parameter=code_parameter,
            valid_days=valid_days,
            accent=accent_color(design),
            logo=logo_url(design, sign_in_url, valid_days, workspace_id),
        )
    elif source == RESET_SOURCE:
        subject, message = _forgot_password_message(code_parameter, sign_in_url)
    elif source == RESEND_CODE_SOURCE:
        subject, message = _resend_code_message(code_parameter, sign_in_url)
    else:
        return event

    response = event.setdefault('response', {})
    response['emailSubject'] = subject
    response['emailMessage'] = message
    return event
