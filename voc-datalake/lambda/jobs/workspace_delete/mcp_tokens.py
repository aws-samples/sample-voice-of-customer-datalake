"""A deleted workspace's MCP credentials (8.00.00, G111; shared/mcp_global_tokens.py, shared/mcp_oauth_grants.py).

A personal MCP token and an OAuth grant minted or approved inside a workspace act in it (its row's ``workspace``,
``WORKSPACE_ATTRIBUTE``) and live, keyed by no workspace, in voc-projects' one ``MCPGTOKEN`` partition: the token row
``TOKEN#{id}`` (a token ``tok_…``, a grant ``oag_…``) and, for a token, its creator pointer
``CREATOR#{sub}#TOKEN#{id}`` (written in the token's own transaction, api/mcp_tokens_handler.py; a grant has none).
Once the workspace is gone every call with them is refused (api/mcp_global_handler.py: the workspace must be active),
and the ``mcp_tokens`` sweep removes them: no row lists a workspace's credentials, so it reads the partition's
``TOKEN#`` rows a page at a time, held by a filter to those naming the workspace and projected to their keys, id,
creator and workspace alone (never a ``secret_hash``; the role's Query is held to those attributes), then for each
its pointer (by the key its row gives) and then the row, a DeleteItem conditional on the row naming this workspace
(TENETS.md D8: IAM's ``dynamodb:LeadingKeys`` binds only the partition, which every workspace's credentials and the
deployment's share). The pointer goes first, so a page cut short leaves the token row, which the next read finds
again. A credential's audit trail (voc-jobs ``MCPAUDIT#{id}``: tool, time, project and outcome, never an argument)
is kept for good, as every audit trail is (handler.py ``KEPT``). Counted: what went (``MCP_TOKENS``, the sweep's own
count of ``release_tokens``' answer), a row moved
meanwhile or already gone (``MCP_TOKENS_NOT_ITS``), an id not shaped like one (``MCP_IDS_MALFORMED``: its row
still deleted by its own key and condition, no pointer reached). One Query of the whole partition per workspace
delete (every credential of the deployment, keys only: a load note, a rare operator job), paged and resumable.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import mcp_global_tokens as gt
from shared.aws import is_conditional_check_failure
from shared.mcp_tokens import TOKEN_ID_PREFIX

#: The counts of the job (handler.py's counts).
MCP_TOKENS: Final = 'mcp_tokens'
MCP_TOKENS_NOT_ITS: Final = 'mcp_tokens_not_its'
MCP_IDS_MALFORMED: Final = 'mcp_token_ids_malformed'
#: A credential's id: a personal token's (shared/mcp_tokens.py ``mint_token``) or a grant's
#: (shared/mcp_oauth_grants.py ``grant_id``).
_TOKEN_ID: Final = re.compile(r'(tok_[0-9a-f]{16}|oag_[0-9a-f]{40})')
#: Every credential row's sort key starts so (``token_sk``); the creator pointers and the backfill's marker do not.
TOKEN_SK_PREFIX: Final = gt.token_sk('')
#: The page's attribute names (the key condition's, the filter's and the projection's).
_NAMES: Final = {'#pk': 'pk', '#sk': 'sk', '#ws': gt.WORKSPACE_ATTRIBUTE, '#id': 'token_id', '#by': 'created_by'}
#: The only attributes a page reads (lib/stacks/workspace-delete-worker.ts ``MCP_TOKEN_ATTRIBUTES`` holds the role's
#: Query to them; test_mcp_tokens_sweep.py keeps the two equal).
TOKEN_FIELDS: Final = tuple(_NAMES.values())


def _start(start: object) -> dict[str, Any]:
    return {'ExclusiveStartKey': dict(start)} if isinstance(start, Mapping) else {}


def token_page(table: Any, ws: str, start: object, limit: int) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """One page of ``MCPGTOKEN``'s ``TOKEN#`` rows (``table``: voc-projects itself, a boto3 Table) naming ``ws``,
    strongly consistent, their ``TOKEN_FIELDS`` alone; the rows and where the next page starts (None: the end). A
    page may hold none (the filter runs after the read) and still have a next one."""
    page = table.query(
        KeyConditionExpression='#pk = :pk AND begins_with(#sk, :token)', FilterExpression='#ws = :ws',
        ProjectionExpression=', '.join(_NAMES), ExpressionAttributeNames=_NAMES, Select='SPECIFIC_ATTRIBUTES',
        ExpressionAttributeValues={':pk': gt.GLOBAL_TOKEN_PK, ':token': TOKEN_SK_PREFIX, ':ws': ws},
        ConsistentRead=True, Limit=limit, **_start(start))
    following = page.get('LastEvaluatedKey')
    return list(page.get('Items') or []), dict(following) if isinstance(following, Mapping) else None


def _pointer_key(row: Mapping[str, Any], token_id: str) -> dict[str, str] | None:
    """A personal token's creator pointer (by its row's creator and id), or None (a grant, or no usable creator)."""
    creator = row.get('created_by')
    if not token_id.startswith(TOKEN_ID_PREFIX) or not isinstance(creator, str):
        return None
    try:
        return {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.creator_index_sk(creator, token_id)}
    except ValueError:
        return None


def release_tokens(table: Any, ws: str, rows: list[dict[str, Any]], count: Callable[[str, int], None],
                   retried: Callable[[Callable[[], Any]], Any]) -> int:
    """Each listed credential of ``ws``: its pointer, then its row, only while the row names ``ws``; how many rows
    went. Each call goes through ``retried`` (sweeps.py ``unthrottled``). Any error but a failed condition is raised
    (the page is then read and released again)."""
    deleted = 0
    for row in rows:
        token_id = str(row.get('sk') or '').removeprefix(TOKEN_SK_PREFIX)
        if not _TOKEN_ID.fullmatch(token_id):
            count(MCP_IDS_MALFORMED, 1)
        elif (pointer := _pointer_key(row, token_id)) is not None:
            retried(lambda pointer=pointer: table.delete_item(Key=pointer))
        key = {'pk': gt.GLOBAL_TOKEN_PK, 'sk': str(row.get('sk') or '')}
        try:
            retried(lambda key=key: table.delete_item(
                Key=key, ConditionExpression='#ws = :ws', ExpressionAttributeNames={'#ws': gt.WORKSPACE_ATTRIBUTE},
                ExpressionAttributeValues={':ws': ws}))
            deleted += 1
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            count(MCP_TOKENS_NOT_ITS, 1)
    # (What went is counted by the job as the sweep's own count, ``MCP_TOKENS``, from this return: handler.py
    # ``DeleteRun._sweep``; counting it here too counted every credential twice.)
    return deleted
