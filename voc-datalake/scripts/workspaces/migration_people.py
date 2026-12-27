"""The migration's dry run, M1b-3 (docs/multi-workspace.md "The members", the row families' "Review links", "Feedback
forms", "The deployment's webhook address" and "MCP tokens and grants", and "The public intake during the freeze"):
who becomes default's member and with which role, the accounts in neither group that own deployment rows, the
tokens and grants, the review links and forms that need a route at M3, the webhook senders, and the freeze's
estimate against each public sender's retry window. It reads only, in bounded pages.

The pure parts (the roles, the verdicts, the estimate) take their readings as arguments; the readers below them take
a boto3 client or table. What they return stays in this process: the report holds counts, project and form ids and
the webhook plugins' ids only, never a sub, a username, an address, a token's or a link's id (a ``shr_`` id is the link's secret), a
schedule's or an object's name.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Final

import migration_quiet as quiet  # this folder, on the path migrate_default.py sets

from shared.company_context import my_context_key
from shared.company_personas import is_company_container
from shared.conversations import conversation_partition
from shared.mcp_global_tokens import (
    GLOBAL_TOKEN_PK,
    STATUS_ACTIVE,
    pinned_project,
    token_sk,
    token_status,
    token_workspace,
)
from shared.mcp_oauth_grants import is_grant
from shared.memory_policy import SCOPE_PERSONAL
from shared.memory_store import scope_pk
from shared.project_access import ADMIN_GROUP, ROLE_ADMIN, ROLE_EDITOR, is_synthetic_subject, project_members
from shared.project_keys import DEPLOYMENT_LINK_REGISTRY_PK
from shared.project_writes import PROJECT_DELETION_ATTRIBUTE, is_project_tombstone, project_meta_key
from shared.review_share_audience import is_active, is_stored_share_id, routing_of, share_key

#: How many project or form ids a detail names (the count is always whole).
FIRST_IDS: Final = 10


class NotRead(RuntimeError):
    """A reading that could not be made (a key DynamoDB left unprocessed, an account with no sub): its check refuses."""


# ── The members (precondition 0) ─────────────────────────────────────────────

#: The core stack's user pool (lib/stacks/core-auth.ts ``new cognito.UserPool(stack, 'VocUserPool', …)``).
USER_POOL_LOGICAL_ID: Final = 'VocUserPool'
#: The deployment's two groups that make a member, and the role each gives (the design's "The members"): ``admins``
#: (shared/project_access.py ``ADMIN_GROUP``) an admin, ``users`` an editor; an account in both is an admin.
#: ``platform-admins`` and ``e2e`` grant nothing by themselves.
USERS_GROUP: Final = 'users'
GROUP_ROLES: Final = ((ADMIN_GROUP, ROLE_ADMIN), (USERS_GROUP, ROLE_EDITOR))
#: Cognito's largest page of ListUsers and ListUsersInGroup.
COGNITO_PAGE: Final = 60


@dataclass(frozen=True)
class People:
    """The pool as M1 needs it: each group's subs and every account's sub with whether it is enabled. Held in this
    process only: the report counts them."""

    groups: Mapping[str, frozenset[str]]
    accounts: Mapping[str, bool]


def member_roles(people: People) -> dict[str, str]:
    """Each member to be and their role: ``users`` editors, ``admins`` admins (an account in both is an admin)."""
    roles: dict[str, str] = {}
    for group, role in reversed(GROUP_ROLES):  # the first group's role is the stronger: it is written last
        roles.update(dict.fromkeys(people.groups.get(group, frozenset()), role))
    return roles


def outside(people: People) -> list[str]:
    """The accounts in neither group (decision 23's: a workspace's member add made them), sorted."""
    return sorted(set(people.accounts) - set(member_roles(people)))


def members_counts(people: People, owning: Mapping[str, bool]) -> dict[str, int]:
    """The members to be, by role; those disabled (an account the pool did not list enabled: it keeps the membership
    its group gives and still cannot sign in); the enabled admins; the accounts in neither group and those of them
    owning deployment rows (one whose rows were not asked about counts as owning: never a pass on it). Counts only."""
    roles, others = member_roles(people), outside(people)
    return {'admin': sum(1 for role in roles.values() if role == ROLE_ADMIN),
            'editor': sum(1 for role in roles.values() if role == ROLE_EDITOR),
            'disabled': sum(1 for sub in roles if people.accounts.get(sub) is not True),
            'enabled_admin': sum(1 for sub, role in roles.items()
                                 if role == ROLE_ADMIN and people.accounts.get(sub) is True),
            'neither_group': len(others),
            'neither_group_owning_rows': sum(1 for sub in others if owning.get(sub) is not False)}


def members_verdict(counts: Mapping[str, int]) -> tuple[bool, str]:
    """Ready only with at least one enabled account to be default's admin and no account in neither group owning
    deployment rows (M2 refuses until the operator resolves each: invited, or left out with its rows kept in the old
    keys; nothing records that choice yet, so M1 refuses too)."""
    owners = counts['neither_group_owning_rows']
    found = (f"{counts['admin']} admins and {counts['editor']} editors to be default's members ({counts['disabled']} "
             f"disabled), {counts['neither_group']} accounts in neither group ({owners} owning deployment rows)")
    refusals = []
    if not counts['enabled_admin']:
        refusals.append("no enabled account would be default's admin")
    if owners:
        refusals.append(f'{owners} accounts in neither group own deployment rows (conversations, memories or objectives): M2 '
                        "refuses until the operator resolves each, invited or left out (the design's \"The members\"), "
                        'and nothing records that choice yet')
    return not refusals, found + (f'; {"; ".join(refusals)}' if refusals else '')


def projects_naming_others(projects: Iterable[tuple[str, frozenset[str]]], members: Iterable[str]) -> list[str]:
    """The projects whose owner or a member (a person, never a service subject) will not be a member of default (S2's
    rule 1: the entry is kept and gives them nothing there), sorted by id."""
    kept = set(members)
    return sorted(project for project, subjects in projects
                  if any(not is_synthetic_subject(sub) and sub not in kept for sub in subjects))


def _cognito_pages(call: Any, kwargs: Mapping[str, Any], token_name: str, max_pages: int,
                   name: str) -> Iterator[Mapping[str, Any]]:
    """A Cognito listing's users over its pages, at most ``max_pages`` (past them: CapReached)."""
    token = None
    for _ in range(max_pages):
        response = call(**kwargs, **({token_name: token} if token else {}))
        yield from response.get('Users', [])
        token = response.get(token_name)
        if not token:
            return
    raise quiet.CapReached(f'more than {max_pages} pages of {name}')


def _sub(user: Mapping[str, Any]) -> str:
    sub = next((str(attribute.get('Value')) for attribute in user.get('Attributes', [])
                if attribute.get('Name') == 'sub' and attribute.get('Value')), None)
    if sub is None:
        raise NotRead('an account with no sub attribute')
    return sub


def pool_people(cognito: Any, pool: str, max_pages: int) -> People:
    """The two groups' members and every account (its ``sub`` and ``Enabled`` alone kept), in bounded pages."""
    groups = {group: frozenset(_sub(user) for user in _cognito_pages(
        cognito.list_users_in_group, {'UserPoolId': pool, 'GroupName': group, 'Limit': COGNITO_PAGE}, 'NextToken',
        max_pages, f'the {group} group')) for group, _role in GROUP_ROLES}
    accounts = {_sub(user): user.get('Enabled') is True for user in _cognito_pages(
        cognito.list_users, {'UserPoolId': pool, 'Limit': COGNITO_PAGE, 'AttributesToGet': ['sub']},
        'PaginationToken', max_pages, 'the accounts')}
    return People(groups, accounts)


def members_to_be(cognito: Any, pool: str, max_pages: int) -> list[tuple[Mapping[str, Any], str]]:
    """M2's member pass (scripts/workspaces/migrate_copy.py ``members``): each member to be as its group lists it
    (``ListUsersInGroup``'s user, its attributes with it) and the role it gets, by ``member_roles``' rule (an account in
    both groups once, as an admin), in bounded pages, sorted by sub. Held in the operator's process only: the step's
    report counts them."""
    listed: dict[str, Mapping[str, Any]] = {}
    groups: dict[str, frozenset[str]] = {}
    for group, _role in GROUP_ROLES:
        users = list(_cognito_pages(cognito.list_users_in_group,
                                    {'UserPoolId': pool, 'GroupName': group, 'Limit': COGNITO_PAGE}, 'NextToken',
                                    max_pages, f'the {group} group'))
        groups[group] = frozenset(_sub(user) for user in users)
        listed.update({_sub(user): user for user in users})
    roles = member_roles(People(groups, {}))
    return [(listed[sub], roles[sub]) for sub in sorted(roles)]


def _any_row(table: Any, partition: str) -> bool:
    found = table.query(Select='COUNT', Limit=1, KeyConditionExpression='#p = :p',
                        ExpressionAttributeNames={'#p': 'pk'}, ExpressionAttributeValues={':p': partition})
    if 'Count' not in found:
        raise NotRead('a counting Query answered no Count')
    return bool(int(found['Count']))


def owns_rows(conversations: Any, aggregates: Any, memory: Any, sub: str) -> bool:
    """Whether an account owns deployment rows, the partitions keyed by its sub alone: its conversations
    (``USER#{sub}``) or its personal memories (``MEM#user#{sub}``, which outlive a deleted conversation), each one
    counting Query of one item, or its objectives (``USERCTX#{sub}`` / ``config``, one GetItem of the key). A row it
    wrote into a project's partition (a board ballot, a comment) is the project's and follows S2's rule 1."""
    if _any_row(conversations, conversation_partition(sub, None)):
        return True
    if _any_row(memory, scope_pk(SCOPE_PERSONAL, sub, workspace=None)):
        return True
    item = aggregates.get_item(Key=my_context_key(sub, workspace=None), ProjectionExpression='#p',
                               ExpressionAttributeNames={'#p': 'pk'}).get('Item')
    return item is not None


def _batch_items(dynamodb: Any, table: str, keys: list[dict[str, str]], projection: tuple[str, ...]
                 ) -> list[dict[str, Any]]:
    """Each key's item with ``projection`` alone, a hundred keys a call; NotRead when DynamoDB leaves one."""
    aliases = {f'#a{index}': name for index, name in enumerate(projection)}
    items: list[dict[str, Any]] = []
    for first in range(0, len(keys), 100):
        response = dynamodb.batch_get_item(RequestItems={table: {
            'Keys': keys[first:first + 100], 'ProjectionExpression': ', '.join(aliases),
            'ExpressionAttributeNames': aliases}})
        if response.get('UnprocessedKeys'):
            raise NotRead('DynamoDB left a key unprocessed')
        items += response.get('Responses', {}).get(table, [])
    return items


def project_people(dynamodb: Any, projects: Any, max_pages: int) -> list[tuple[str, frozenset[str]]]:
    """Each registered deployment project's id and the subjects it names: its ``owner_sub`` and its members' keys
    (shared/project_access.py ``project_members``: a viewer's or an editor's)."""
    keys = [{'pk': f'PROJECT#{project}', 'sk': 'META'} for project in quiet.registry_ids(projects, max_pages)]
    found = []
    for item in _batch_items(dynamodb, projects.name, keys, ('pk', 'owner_sub', 'members')):
        owner = item.get('owner_sub')
        subjects = set(project_members(item)) | ({owner} if isinstance(owner, str) and owner else set())
        found.append((str(item['pk']).removeprefix('PROJECT#'), frozenset(subjects)))
    return found


# ── The tokens and grants (precondition 0) ───────────────────────────────────

#: A token's or a grant's row (shared/mcp_global_tokens.py ``token_sk``): ``MCPGTOKEN`` / ``TOKEN#{id}``; the
#: creator index's ``CREATOR#…`` rows and the migration marker sort apart.
TOKEN_SK_PREFIX: Final = token_sk('')
#: What a token's reading keeps: never its name, its secret hash or its id.
TOKEN_ATTRIBUTES: Final = ('created_by', 'project_id', 'workspace', 'revoked_at', 'expires_at', 'kind')


def token_rows(projects: Any, max_pages: int) -> list[dict[str, Any]]:
    """Every row of the tokens' partition, its ``TOKEN_ATTRIBUTES`` alone, in two bounded Queries: one of the rows
    holding a secret hash, one of the rest, so the hash is never read (``secret_hash`` becomes a flag here,
    which shared/mcp_oauth_grants.py ``is_grant`` reads)."""
    aliases = {f'#a{index}': name for index, name in enumerate(TOKEN_ATTRIBUTES)}
    return [{**item, 'secret_hash': hashed}
            for hashed, test in ((True, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))
            for item in quiet.query_items(projects, {
                'KeyConditionExpression': '#p = :p AND begins_with(#k, :token)', 'FilterExpression': test,
                'ProjectionExpression': ', '.join(aliases),
                'ExpressionAttributeNames': {'#p': 'pk', '#k': 'sk', '#h': 'secret_hash', **aliases},
                'ExpressionAttributeValues': {':p': GLOBAL_TOKEN_PK, ':token': TOKEN_SK_PREFIX}},
                max_pages, 'the tokens')]


def token_counts(rows: Iterable[Mapping[str, Any]], members: Iterable[str], now: datetime) -> dict[str, dict[str, int]]:
    """The deployment's tokens and grants (a row naming no workspace, ``token_workspace``): those live
    (``token_status`` active), pinned to a project and not, and those whose owner (``created_by``) will not be a
    member of default (they would stop working there), and those not live."""
    kept = set(members)
    fields = ('live', 'pinned', 'unpinned', 'owner_not_member', 'not_live')
    counts: dict[str, dict[str, int]] = {kind: dict.fromkeys(fields, 0) for kind in ('tokens', 'grants')}
    for row in rows:
        if token_workspace(row) is not None:
            continue
        entry = counts['grants' if is_grant(row) else 'tokens']
        if token_status(row, now) != STATUS_ACTIVE:
            entry['not_live'] += 1
            continue
        entry['live'] += 1
        entry['pinned' if pinned_project(row) is not None else 'unpinned'] += 1
        entry['owner_not_member'] += int(row.get('created_by') not in kept)
    return counts


def tokens_detail(counts: Mapping[str, Mapping[str, int]]) -> str:
    return '; '.join(f"{kind}: {entry['live']} live ({entry['pinned']} pinned, {entry['unpinned']} not), "
                     f"{entry['owner_not_member']} of their owners not to be members (they would stop working in "
                     f"default), {entry['not_live']} revoked or expired" for kind, entry in counts.items())


# ── The review links and the forms (precondition 0) ──────────────────────────

#: The forms' partition and their rows (api/feedback_form_handler.py: ``FEEDBACK_FORM`` / ``FORM#{id}``; revisions,
#: funnels and sessions sort apart).
FORMS_PK: Final = 'FEEDBACK_FORM'
FORM_SK_PREFIX: Final = 'FORM#'
#: The one form id the public routes route (api/feedback_form_handler.py ``_ROUTABLE_FORM_ID``: a workspace form's
#: ``ff_`` and 32 hex): every other id (a deployment form's ``fd_``, an older 8-character one) is looked up nowhere,
#: so its embed would not reach default after M3. Copied, not imported (the handler needs the API's environment): a
#: test holds it to the handler's text.
ROUTABLE_FORM_ID: Final = re.compile(r'ff_[0-9a-f]{32}')


def link_rows(dynamodb: Any, projects: Any, max_pages: int) -> list[dict[str, Any]]:
    """Each link the deployment's registry lists (``DOCSHARE_IDS``, its marker row left out), its ``DOCSHARE#{id}``
    row's revoked flag, expiry and workspace field alone."""
    ids = [share for share in quiet.registry_ids(projects, max_pages, DEPLOYMENT_LINK_REGISTRY_PK,
                                                 'the review links registry') if is_stored_share_id(share)]
    return _batch_items(dynamodb, projects.name, [share_key(share) for share in ids],
                        ('pk', 'revoked', 'expires_at_epoch', 'workspace_id'))


def live_links(rows: Iterable[Mapping[str, Any]], now: datetime) -> int:
    """The deployment's own links (shared/review_share_audience.py ``routing_of``: a row naming no workspace) still
    live (``is_active``): each needs its route at M3."""
    epoch = int(now.timestamp())
    return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None and is_active(own, epoch))


def deleted_project_links(dynamodb: Any, projects: Any, max_pages: int) -> dict[str, int]:
    """The deployment's review links whose project it deleted, by project: each link the registry lists
    (``DOCSHARE_IDS`` / ``{share id}``, its ``project_id``; the marker and any key not shaped like a link left out)
    whose project's ``META`` is a tombstone (shared/project_writes.py ``is_project_tombstone``: a finished or a
    stopped delete) or missing, as the projects' wave's ``docshares`` step judges it (``deleted_project_link``) and
    scripts/projects/sweep_deleted_project_reviews.py finds them; the persona library's container is never a project.
    Reads the registry in bounded pages and each named project's ``META`` (a hundred a call); answers the projects'
    ids and link counts alone, never a link's id (its secret)."""
    rows = quiet.query_items(projects, {
        'KeyConditionExpression': '#p = :p', 'ProjectionExpression': '#s, #j',
        'ExpressionAttributeNames': {'#p': 'pk', '#s': 'sk', '#j': 'project_id'},
        'ExpressionAttributeValues': {':p': DEPLOYMENT_LINK_REGISTRY_PK}}, max_pages, 'the review links registry')
    links = Counter(str(row['project_id']) for row in rows
                    if is_stored_share_id(row.get('sk')) and _registered_project(row.get('project_id')))
    keys = [project_meta_key(project, workspace=None) for project in sorted(links)]
    metas = {str(item['pk']).removeprefix('PROJECT#'): item
             for item in _batch_items(dynamodb, projects.name, keys, ('pk', 'status', PROJECT_DELETION_ATTRIBUTE))}
    return {project: count for project, count in sorted(links.items())
            if project not in metas or is_project_tombstone(metas[project])}


def _registered_project(project_id: object) -> bool:
    """A link registry row's project, as the sweep reads it: a non-empty id with no ``#``, never the persona
    library's container."""
    return isinstance(project_id, str) and bool(project_id) and '#' not in project_id \
        and not is_company_container(project_id)


def form_rows(aggregates: Any, max_pages: int) -> list[tuple[str, bool]]:
    """Each deployment form's id and whether it is enabled, in bounded pages: read as the public route reads it
    (api/feedback_form_handler.py ``_open_form``: any truthy ``enabled``, so a form saved before 7.71.00's boolean
    check with ``"true"`` or ``1`` takes submissions and counts as enabled)."""
    items = quiet.query_items(aggregates, {
        'KeyConditionExpression': '#p = :p AND begins_with(#k, :form)', 'ProjectionExpression': '#k, #e',
        'ExpressionAttributeNames': {'#p': 'pk', '#k': 'sk', '#e': 'enabled'},
        'ExpressionAttributeValues': {':p': FORMS_PK, ':form': FORM_SK_PREFIX}}, max_pages, 'the forms')
    return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', False))) for item in items]


def forms_verdict(links: int, forms: Iterable[tuple[str, bool]]) -> tuple[bool, str, dict[str, Any]]:
    """Refuses while an enabled deployment form has an id the public routes do not route (its embed would stop at
    M3); the live links are counted (each a route to write at M3)."""
    listed = list(forms)
    enabled = sorted(form for form, on in listed if on)
    unroutable = [form for form in enabled if not ROUTABLE_FORM_ID.fullmatch(form)]
    block = {'live_links': links, 'forms': len(listed), 'enabled_forms': len(enabled),
             'enabled_unroutable': len(unroutable), 'first_unroutable': unroutable[:FIRST_IDS]}
    found = f'{links} live review links and {len(enabled)} enabled forms, each to route at M3'
    if not unroutable:
        return True, found, block
    return False, (f'{found}; {len(unroutable)} enabled forms have an id the public routes do not route (only ff_ '
                   f'and 32 hex): {", ".join(unroutable[:FIRST_IDS])}'), block


# ── The webhook senders (precondition 0) ─────────────────────────────────────

#: A webhook's deliveries (plugins/_shared/base_webhook.py ``metric_name="WebhookItemsIngested"``, in shared/logging.py's
#: namespace ``VoC``, its ``service`` dimension the function's POWERTOOLS_SERVICE_NAME, lib/stacks/api-stack.ts
#: ``voc-webhook-${plugin.id}``), daily over the 30 days the old address keeps delivering.
WEBHOOK_NAMESPACE: Final = 'VoC'
WEBHOOK_METRIC: Final = 'WebhookItemsIngested'
WEBHOOK_SERVICE: Final = 'voc-webhook-{plugin}'
WEBHOOK_DAYS: Final = 30
DAY_SECONDS: Final = 86_400


def _plugin_manifests(plugins: Path) -> list[Path]:
    """Each plugin's manifest in a checkout's plugins folder, sorted (lib/plugin-loader.ts: a folder with a
    ``manifest.json`` whose name does not start with ``_``)."""
    return sorted(manifest for manifest in plugins.glob('*/manifest.json') if not manifest.parent.name.startswith('_'))


def checkout_plugins(plugins: Path) -> list[str]:
    """Each plugin of the checkout, by its folder, sorted."""
    return [manifest.parent.name for manifest in _plugin_manifests(plugins)]


def webhook_plugins(plugins: Path) -> list[str]:
    """Each plugin whose manifest declares an enabled webhook (lib/plugin-loader.ts ``getPluginsWithWebhook``),
    sorted."""
    found = []
    for manifest in _plugin_manifests(plugins):
        webhook = json.loads(manifest.read_text('utf-8')).get('infrastructure', {}).get('webhook') or {}
        if webhook.get('enabled') is True:
            found.append(manifest.parent.name)
    return found


def deliveries(cloudwatch: Any, plugin: str, now: datetime) -> int | None:
    """The items a plugin's webhook queued over the last 30 days (a metric names no workspace, so any delivery
    counts); None when CloudWatch's answer holds no datapoints list (not read)."""
    response = cloudwatch.get_metric_statistics(
        Namespace=WEBHOOK_NAMESPACE, MetricName=WEBHOOK_METRIC,
        Dimensions=[{'Name': 'service', 'Value': WEBHOOK_SERVICE.format(plugin=plugin)}],
        StartTime=now - timedelta(days=WEBHOOK_DAYS), EndTime=now, Period=DAY_SECONDS, Statistics=['Sum'])
    points = response.get('Datapoints')
    return None if points is None else int(sum(float(point.get('Sum', 0)) for point in points))


def webhooks_verdict(found: Mapping[str, int | None]) -> tuple[bool, str]:
    """Passes once every plugin's deliveries were read, naming those that received some (each to reconfigure to
    default's address within the 30 days)."""
    unread = sorted(plugin for plugin, count in found.items() if count is None)
    if unread:
        return False, f'deliveries not read: {", ".join(unread)}'
    senders = sorted(plugin for plugin, count in found.items() if count)
    if not senders:
        return True, f'{len(found)} plugins with a webhook, none delivered in the last {WEBHOOK_DAYS} days'
    return True, (f'{len(found)} plugins with a webhook; delivered in the last {WEBHOOK_DAYS} days, each to reconfigure '
                  f"to default's address within the 30 days: {', '.join(senders)}")


# ── The freeze and the public senders (precondition 0) ───────────────────────

#: The freeze's fixed wait (the design's "The cut-over mark", step 1): the longest a function runs (15 minutes, the
#: stream Lambda's, lib/stacks/api-assistant-lambdas.ts ``CHAT_STREAM_TIMEOUT``) plus twice the freeze row's
#: 30-second cache. The rest of the freeze (the delta's read of every row, the verify's read-back, the routes, the
#: counters, the hold, the last read) is the families' rows and the objects counted here, at a rate only the
#: rehearsal measures: so the estimate is a lower bound.
LONGEST_FUNCTION_SECONDS: Final = 15 * 60
FREEZE_CACHE_SECONDS: Final = 30
FIXED_WAIT_SECONDS: Final = LONGEST_FUNCTION_SECONDS + 2 * FREEZE_CACHE_SECONDS


@dataclass(frozen=True)
class Sender:
    """A public sender: how long it keeps and retries a submission the freeze refused by itself (0: it does not),
    and what becomes of that submission."""

    name: str
    retry_seconds: int
    then: str


#: Each webhook plugin's sender, held by a test to the plugin's code.
WEBHOOK_SENDERS: Final[Mapping[str, Sender]] = {
    'github_issues': Sender('github_issues webhook', 0,
                            'the sender does not redeliver a failed delivery; the scheduled poll (rate 30 minutes) '
                            'picks the item up after the freeze only when its schedule is on (it ships off)'),
}
#: The other public senders, each held by a test to its code.
PUBLIC_SENDERS: Final = (
    Sender("the forms' widget", 0, 'no automatic retry and nothing kept: the open page keeps the answers and shows '
                                   'Try again; a person who leaves the page loses the submission'),
    Sender("the review links' reviewers", 0, 'no automatic retry: the comment box keeps its text and the reviewer '
                                             'sends it again'),
)


def freeze_estimate(rows: int | None, objects: int | None) -> tuple[bool, str, dict[str, Any]]:
    """The freeze's lower bound and its parts; refuses when the rows or the objects were not counted."""
    block = {'fixed_wait_seconds': FIXED_WAIT_SECONDS, 'longest_function_seconds': LONGEST_FUNCTION_SECONDS,
             'cache_seconds': FREEZE_CACHE_SECONDS, 'rows_to_read': rows, 'objects_to_copy': objects}
    if rows is None or objects is None:
        unread = [name for name, count in (('rows', rows), ('objects', objects)) if count is None]
        return False, f'not estimated: the {" and the ".join(unread)} not counted', block
    return True, (f'at least {FIXED_WAIT_SECONDS // 60} minutes: the wait ({LONGEST_FUNCTION_SECONDS // 60} minutes '
                  f'and twice the {FREEZE_CACHE_SECONDS}-second cache), then one read of {rows} rows, their read-back '
                  f'and the routes, and {objects} current objects compared: the rehearsal measures their time'), block


def senders_verdict(plugins: Iterable[str]) -> tuple[bool, str]:
    """Passes, naming each public sender whose window is shorter than the freeze's lower bound (the operator chooses
    the window: the design's open item) and each webhook plugin whose sender's window is not known."""
    listed = list(plugins)
    senders = [*(WEBHOOK_SENDERS[plugin] for plugin in listed if plugin in WEBHOOK_SENDERS), *PUBLIC_SENDERS]
    unknown = [plugin for plugin in listed if plugin not in WEBHOOK_SENDERS]
    shorter = [f'{sender.name} ({sender.then})' for sender in senders if sender.retry_seconds < FIXED_WAIT_SECONDS]
    detail = (f'{len(senders)} public senders; shorter than the freeze (at least {FIXED_WAIT_SECONDS // 60} minutes): '
              + ('; '.join(shorter) if shorter else 'none'))
    return True, detail + (f'; window not known: {", ".join(unknown)}' if unknown else '')
