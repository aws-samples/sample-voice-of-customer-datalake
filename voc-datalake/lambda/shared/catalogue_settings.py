"""Every attribute a configuration row of ``voc-aggregates`` may store (8.00.00, G140; TENETS.md D7).

The configuration rows are one partition per kind, ``SETTINGS#{kind}`` (a workspace's own, for the kinds in
shared/workspace_settings.py ``WORKSPACE_SETTINGS_KINDS``: ``WS#{ws}#SETTINGS#{kind}``): the brand, the categories,
the dimensions, the source profiles, the AI-model picks and their deploy-time default, the company context, the design
system (its ``config`` row and each design reference's ``REF#{id}`` row, in the one partition), the email inbox's caps,
the leadership view's baselines, in-app micro-feedback, the resolved problems, and the deployment's own: the start
theme, the alerting switch, the fallback owner's pointer and three caches of the AWS account's state (the model check,
the models' quotas, the image model's quota). ``PARTITIONS`` names each; ``ELSEWHERE`` names the ``SETTINGS``
partitions other tables hold (Radar's, the engineering agents', the participants'), which are not described here.
shared/test/test_data_catalogues.py holds the partitions and the attributes to the code that writes them. Allowed
values are read from the code that enforces them.
"""
from __future__ import annotations

from typing import Final

from shared.adoption import ARTIFACT_TYPES
from shared.adoption import REASON as ADOPTION_REASON
from shared.app_feedback import ACTIONS as APP_FEEDBACK_ACTIONS
from shared.app_feedback import REASON as APP_FEEDBACK_REASON
from shared.appearance import THEME_IDS
from shared.catalogue_kit import Dataset, elsewhere, field
from shared.company_context import REFERENCE_KINDS
from shared.migration_writes import MIGRATED_AT, MIGRATED_FROM
from shared.model_check import NOT_NAMED, STARTERS
from shared.source_profiles import PII_POLICIES
from shared.workspace_settings import WORKSPACE_SETTINGS_KINDS

#: Every configuration partition of voc-aggregates, as the deployment's key is spelled (a workspace's: ``WS#{ws}#``
#: before it, for the kinds of ``WORKSPACE_SETTINGS_KINDS``).
PARTITIONS: Final[tuple[str, ...]] = (
    'SETTINGS#brand',
    'SETTINGS#resolved_problems',
    'SETTINGS#categories',
    'SETTINGS#dimensions',
    'SETTINGS#sources',
    'SETTINGS#model',
    'SETTINGS#model_default',
    'SETTINGS#model_check',
    'SETTINGS#model_quotas',
    'SETTINGS#image_model_quota',
    'SETTINGS#appearance',
    'SETTINGS#alerts',
    'SETTINGS#adoption',
    'SETTINGS#app_feedback',
    'SETTINGS#email_intake',
    'SETTINGS#company_context',
    'SETTINGS#design_system',
    'SETTINGS#fallback_owner',
)

#: The ``SETTINGS`` partitions the code writes to another table (a workspace's: ``WS#{ws}#`` before it), by table.
ELSEWHERE: Final[dict[str, str]] = {
    'SETTINGS#radar': 'voc-radar',
    'SETTINGS#engineering': 'voc-agents',
    'SETTINGS#engineering_setup': 'voc-agents',
    'SETTINGS': 'voc-participants',
}

#: The writers, in a deployment's life order (the served catalogue's ``steps``).
STEPS: Final[dict[str, str]] = {
    'deploy': "Deploy-time seeds: the default model's pin (custom_resources/model_pin.py) and a new deployment's "
              'source profiles with the `redact` default (custom_resources/source_policy_default.py)',
    'settings_api': "An admin's save through the settings API (api/settings_handler.py): PUT /settings/brand, "
                    '/categories, /dimensions, /sources, /model, /email-inbox, /company-context and /design-system; '
                    "a workspace's row by its admins (shared/workspace_config.py)",
    'resolved': 'PUT /settings/resolved-problems: a problem marked resolved or not (in a workspace, by its editors and '
                'admins); expired entries pruned when the cap is reached',
    'adoption': "PUT /settings/adoption: the leadership view's baselines (shared/adoption_routes.py)",
    'app_feedback': "PUT /settings/app-feedback: in-app micro-feedback's form and actions "
                    '(shared/app_feedback_routes.py)',
    'appearance': "PUT /settings/appearance: the deployment's start theme, platform admins only "
                  '(shared/appearance_routes.py)',
    'alerts': 'PUT /logs/alerts and the alert recipients routes (api/logs_handler.py, shared/ops_alerts_service.py)',
    'user_flags': "PUT /users/{username}/flags and an admin's demotion: the fallback owner's pointer, in one "
                  'transaction with the flag rows (shared/user_flags.py set_flags)',
    'logo': "The company logo: POST /settings/design-system/logo records the pending upload, and GET "
            '/settings/design-system promotes it once it landed (api/settings_handler.py `_current_logo_key`)',
    'design_refs': "A design reference's routes: POST /settings/design-system/references, its refresh and its "
                   'archive (DELETE) (api/settings_handler.py)',
    'design_capture': "A reference's read: its outcome (shared/design_references.py record_outcome, from the settings "
                      'worker twin and voc-design-capture, design_capture/capture_worker.py) and its rendered logo '
                      '(design_capture/logo_job.py)',
    'model_check': 'The model check: its claim (a reader or an admin, the settings API) and its run in the settings '
                   'worker twin, which rewrites the row whole (shared/model_check.py)',
    'quota_cache': "The Service Quotas caches: the models' tokens-per-minute (shared/model_quota_store.py) and the "
                   "image model's (shared/image_model_quota.py), a refresh's claim and its save",
    'move_windows': "The 7.133.00 upgrade step that takes the retention windows out of the deployment's source "
                    'profiles (scripts/retention/move_windows.py)',
    'migration': "The workspace migration's copy of the deployment's rows into `default`'s "
                 '(scripts/workspaces/migrate_copy.py, migration_copy.py copied_item)',
}

#: A design reference's ``status``: set on create and refresh (api/settings_handler.py), by a read's outcome
#: (shared/design_references.py ``ready_outcome``, ``error_outcome``) and by the archive.
REFERENCE_STATUSES: Final = ('pending', 'ready', 'error', 'archived')
#: The model check's starter, as kept (shared/model_check.py ``STARTERS`` and ``NOT_NAMED``).
CHECK_STARTERS: Final = (*sorted(STARTERS), NOT_NAMED)
#: Why the row was written (shared/adoption.py ``REASON``, shared/app_feedback.py ``REASON``).
REASONS: Final = (ADOPTION_REASON, APP_FEEDBACK_REASON)

_WORKSPACE_KINDS: Final = ', '.join(f'`{kind}`' for kind in WORKSPACE_SETTINGS_KINDS)
#: Every writer that makes a row.
_ALL: Final = tuple(STEPS)
_S: Final = ('settings_api',)
_REF: Final = ('design_refs', 'design_capture')

FIELDS: Final = (
    # keys
    field('pk', 'string', _ALL, f"`SETTINGS#{{kind}}`: the kind of configuration (a workspace's own, for "
          f'{_WORKSPACE_KINDS}: `WS#{{ws}}#SETTINGS#{{kind}}`)' + elsewhere(ELSEWHERE), always=True, key=True, values=PARTITIONS),
    field('sk', 'string', _ALL, '`config` for every kind but the three caches, `model_check`, `model_quotas` and '
          '`image_model_quota` (`current`); in `SETTINGS#design_system` also `REF#{ref_id}`, one design reference',
          always=True, key=True),
    # the brand
    field('brand_name', 'string', _S, "`brand` rows: the brand's name, as an admin typed it"),
    field('brand_handles', 'list', _S, "`brand` rows: the brand's social handles (normally the company's own)"),
    field('hashtags', 'list', _S, '`brand` rows: the hashtags to track'),
    field('urls_to_track', 'list', _S, '`brand` rows: the URLs to track'),
    field('form_theme', 'map', _S, "`brand` rows: the feedback forms' brand theme (colours, radius, mode, dark "
          'palette, font, text size: shared/form_theme.py); removed when an admin clears it'),
    # the resolved problems
    field('resolved', 'map', ('resolved',), '`resolved_problems` rows: `{category:subcategory:problem: '
          '{resolved_at}}`, the problems marked resolved; an entry past its days is read as unresolved and pruned',
          pii='derived_text'),
    # the taxonomy
    field('categories', 'list', _S, '`categories` rows: `[{id?, name, description, product?, owners?: [{sub, '
          'username, email}], subcategories?: [{id?, name, description}]}]` (shared/category_config.py)',
          pii='personal'),
    field('dimensions', 'list', _S, '`dimensions` rows: `[{key, label, description?, infer, parent?, values: '
          '[{name, label?, description?, parent_value?}]}]` (shared/dimension_config.py)', pii='derived_text'),
    # the source profiles
    field('sources', 'list', ('settings_api', 'deploy', 'move_windows'), '`sources` rows: the source profiles, '
          '`[{id, label, pii, restricted, dimension_defaults, tags, pii_llm?, radar_brand?, radar_domains?}]` '
          '(shared/source_profiles.py); a profile saved before 7.133.00 may still hold `retention_days` and '
          '`retention_legal_basis` until the upgrade step strips them', pii='derived_text'),
    field('default_pii', 'string', ('settings_api', 'deploy'), "`sources` rows: the PII policy of the scope's "
          'sources without a profile (absent: the legacy default)', values=PII_POLICIES),
    field('default_pii_set', 'map', ('settings_api', 'deploy'), '`sources` rows: who set `default_pii` and when, '
          "`{by: {sub, kind}, at}` (a new deployment's seed: `{by: {kind: deployment}, at, release}`)",
          pii='personal'),
    field('release', 'string', ('deploy', 'model_check'), "The release that wrote the row: `model_check`'s every "
          "check; a `sources` row only as a new deployment's seed wrote it, until the first save"),
    # the AI models
    field('surfaces', 'map', _S, '`model` rows: `{surface: model id}`, the picks per AI surface'),
    field('model_id', 'string', ('settings_api', 'deploy', 'quota_cache'), 'A model id: on `model` the pick for '
          'every surface (absent: Automatic); on `model_default` the model pinned at deploy; on `image_model_quota` '
          'the image model the cached quota is of'),
    field('checked_at', 'number', ('model_check',), '`model_check`: when the last check ran (epoch seconds)'),
    field('full_at', 'number', ('model_check',), '`model_check`: when the last check that was not a retry ran (epoch '
          "seconds): the day's re-read is judged from it"),
    field('by', 'string', ('model_check',), "`model_check`: the kind of the check's starter, never who",
          values=CHECK_STARTERS),
    field('trigger', 'string', ('model_check',), '`model_check`: why the check ran (`admin`, `release`, `offer`, '
          '`age`, `retry`, `first`; `unknown` for an event that named none)'),
    field('quotas_read', 'boolean', ('model_check',), "`model_check`: whether the check read the quotas afresh"),
    field('models', 'map', ('model_check',), '`model_check`: `{model id: {family, status, read, carried, '
          "last_failure?, last_failure_at?}}`, each offered model's verdict"),
    field('refresh_requested_at', 'number', ('model_check', 'quota_cache'), '`model_check`, `model_quotas` and '
          "`image_model_quota`: a check's or a refresh's claim (epoch seconds), cleared by the save that rewrites "
          'the row; a row may hold only it'),
    field('values', 'map', ('quota_cache',), '`model_quotas`: `{quota name: tokens per minute}` as Service Quotas '
          'answered'),
    field('codes', 'map', ('quota_cache',), '`model_quotas`: `{quota name: Service Quotas code}`'),
    field('names', 'list', ('quota_cache',), '`model_quotas`: the quota names the listing read'),
    field('fetched_at', 'number', ('quota_cache', 'design_capture'), 'When the data was read: on `model_quotas` and '
          '`image_model_quota` (the most) epoch seconds, a number; on a `REF#` row an ISO 8601 string, when its '
          'read ended'),
    field('name', 'string', ('quota_cache',), "`image_model_quota`: the image model's quota name"),
    field('value', 'number', ('quota_cache',), "`image_model_quota`: the image model's quota (requests per minute)"),
    # the deployment's own switches
    field('default_theme', 'string', ('appearance',), "`appearance`: the deployment's start theme", values=THEME_IDS),
    field('enabled', 'boolean', ('alerts', 'app_feedback'), '`alerts`: whether an admin turned the alarms on; '
          '`app_feedback`: whether the control shows'),
    field('pending', 'map', ('alerts',), '`alerts`: `{email: SNS subscription ARN}`, the recipients not yet '
          'confirmed', pii='personal'),
    # the leadership view and in-app micro-feedback
    field('baselines', 'map', ('adoption',), '`adoption`: `{artifact type: hours}`, what one takes by hand',
          values=ARTIFACT_TYPES),
    field('note', 'string', ('adoption',), "`adoption`: the admin's note on where the hours come from (or null)",
          pii='derived_text'),
    field('reason', 'string', ('adoption', 'app_feedback'), '`adoption` and `app_feedback`: why the row was written',
          values=REASONS),
    field('form_id', 'string', ('app_feedback',), '`app_feedback`: the feedback form that receives the responses '
          '(or null)'),
    field('actions', 'list', ('app_feedback',), '`app_feedback`: the key actions the control follows',
          values=APP_FEEDBACK_ACTIONS),
    # the email inbox
    field('daily_cap', 'number', _S, '`email_intake`: the emails the inbox takes a day'),
    field('sender_daily_cap', 'number', _S, '`email_intake`: the emails it takes from one sender a day'),
    field('daily_model_calls', 'number', _S, '`email_intake`: the model calls it makes a day'),
    field('address_enabled', 'boolean', _S, "`email_intake`, a workspace's row only: whether its `{slug}@` address "
          'answers'),
    # the company context
    field('vision', 'string', _S, "`company_context`: the company's vision (markdown)", pii='derived_text'),
    field('objectives', 'list', _S, "`company_context`: the company's objectives, `[{id, title, description, "
          'horizon, due?}]`', pii='derived_text'),
    # the design system (its config row)
    field('tokens', 'map', _S, '`design_system` `config`: `{colors, typography, spacing?, radius?}`, the design '
          'tokens'),
    field('guidelines', 'string', _S, '`design_system` `config`: the design guidelines (markdown)',
          pii='derived_text'),
    field('components', 'list', _S, '`design_system` `config`: the design components (at most 30, '
          'shared/design_components.py)', pii='derived_text'),
    field('logo_url', 'string', _S, '`design_system` `config`: an https logo URL an admin typed'),
    field('logo_s3_key', 'string', ('settings_api', 'logo'), "`design_system` `config`: the company logo's object "
          '(an upload once promoted, or a drafted logo)'),
    field('logo_pending_s3_key', 'string', ('settings_api', 'logo'), '`design_system` `config`: a logo upload not '
          'promoted yet (a row may hold only it and `updated_at`)'),
    # who and when
    field('updated_at', 'string', ('deploy', 'settings_api', 'adoption', 'app_feedback', 'appearance', 'alerts',
                                   'user_flags', 'logo', 'design_refs', 'design_capture'),
          'When the row last changed (ISO 8601); every kind but `model_default` and the three caches'),
    field('updated_by', 'string', ('deploy', 'settings_api', 'adoption', 'app_feedback', 'appearance', 'alerts'),
          'Who saved the row, in two shapes. A string on most kinds (the type given): `categories`, `dimensions`, '
          '`sources` and `email_intake` the username, else email, else sub (a seed: `deployment`); `appearance` '
          'the sub; `alerts` the email, else the sub. A map `{sub, kind}` on `adoption` and `app_feedback`',
          pii='personal'),
    field('updated_by_username', 'string', _S, "`company_context` and `design_system` `config`: the saver's "
          'username (or null)', pii='personal'),
    # a design reference (REF# rows)
    field('id', 'string', ('design_refs',), '`REF#` rows: the reference id, `ref_…`'),
    field('kind', 'string', ('design_refs',), '`REF#` rows: what the reference is', values=REFERENCE_KINDS),
    field('title', 'string', ('design_refs',), '`REF#` rows: its title, as an admin typed it', pii='derived_text'),
    field('url', 'string', ('design_refs',), '`REF#` rows: its https URL (a link kind)'),
    field('status', 'string', _REF, '`REF#` rows: its state; a read moves it to `ready` or `error`',
          values=REFERENCE_STATUSES),
    field('created_at', 'string', ('design_refs',), '`REF#` rows: when it was added (ISO 8601)'),
    field('s3_key', 'string', ('design_refs',), '`REF#` rows: the uploaded object (an upload kind)'),
    field('content_type', 'string', ('design_refs',), "`REF#` rows: the upload's MIME type"),
    field('extracted_summary', 'string', ('design_capture',), "`REF#` rows: the model's summary of the reference",
          pii='derived_text'),
    field('extracted_design', 'map', _REF, '`REF#` rows: the design read from it (tokens, components, '
          '`guidelines_md`, `logo`, `icons`, theme variants); the archive removes its logo previews and icons',
          pii='derived_text'),
    field('error', 'string', _REF, "`REF#` rows: the last read's failure, cleared by a refresh or a success"),
    # the fallback owner
    field('sub', 'string', ('user_flags',), "`fallback_owner`: the fallback owner's Cognito sub (absent: nobody)",
          pii='personal'),
    field('username', 'string', ('user_flags',), "`fallback_owner`: the fallback owner's username", pii='personal'),
    # the workspace migration's copy
    field(MIGRATED_FROM, 'map', ('migration',), "A row the migration copied into `default`'s: `{pk, sk}`, the "
          "deployment's row it came from (gone with the next whole save)"),
    field(MIGRATED_AT, 'string', ('migration',), 'When the migration wrote that copy (ISO 8601)'),
)

DATASET: Final = Dataset('settings', 'voc-aggregates', STEPS, FIELDS)
