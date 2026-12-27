"""(The engineering model plan, part E) The benchmark's driver for a real-model comparison: a role mapping (an arm:
a bundle's skills) on the benchmark's cases, each session on a metered Converse client, its spend measured and capped.

``python -m engineering.benchmark.drive --arm a|old --ledger FILE [--new-ledger] --cap-usd N [--total-cap-usd N]
[--models bedrock --region R | --models fake] [--cases ID,...] [--repeats N] --out FILE``

- **The arm** is a bundle's skills: ``a`` the tree's bundle; ``old`` the mapping before the engineering model plan,
  ``OLD_BUNDLE_PATH`` at ``OLD_COMMIT`` read from this checkout's git (no replace objects, none of the caller's
  ``GIT_*`` variables, no fsmonitor, no lazy fetch, bounded in time) and held to its known sha256. A case runs the
  role its kind names (``ROLE_OF``), at that skill's model and effort; the platform rules are the tree's. Every
  session names its arm and its bundle.
- **The spend: each answer's usage at the listed prices, every unanswered send at its worst case (not the bill:
  compare the ledger with the account's bill after); it fails closed, send by send.** The ledger (``--ledger``;
  ``--new-ledger`` starts one, else it must exist) is one JSON line a record: a ``reserve`` (a send's worst case,
  written and synced before the send) and a ``call`` (what that send cost, settling it). One command holds it at a
  time (an exclusive lock on the ledger file itself for the command's life, read through that lock), and a ledger
  that changed under its command (its size, its bytes, an edit in place of the same size too, or another file at
  its path; looked at before every write and at the command's end) stops it. Before every send of every
  Converse call (the first, and each resend botocore makes: its ``before-send`` event) the send's worst case
  (``worst_call_usd``: the request's bytes as input tokens with a margin, and its own ``maxTokens`` as output, at its
  profile's price) is refused (``CapReached``: the send never goes) when it would take this command past
  ``--cap-usd`` or the ledger past ``--total-cap-usd`` (at most ``COMPARISON_CAP_USD``), and so is a call to a model
  with no price or no output cap (a call makes up to 8 sends: botocore's 8 attempts). (8.00.00) Every send is priced
  by its model's long-context tier (``caps.TokenPrices.for_call``, the rule of shared/model_prices.py
  ``past_threshold``): its worst case past the tier's threshold at the tier's figures, its answer by its own measured
  input; Haiku 5.5's tier alone (its Amazon Bedrock model card: prompts over 100,000 tokens; the other models' cards
  name none), ``us.`` too (``comparison_prices``). The model's client failing (its credentials, its access, a fault
  after its retries) stops the command: the session ends ``error``, not counted as the arm's (``stopped`` names it);
  the harness's read timeout is the arm's own (``failed``, the command going on). A send answered as a throttle
  settles at $0 (refused before the model ran), and so does a call Bedrock's client failed before its first send (its
  credentials); the call's answer settles its last send at its own usage, priced by ``caps.token_usd``
  (``comparison_prices``: the tree's global rows and long-context tiers, ``us.`` 10% more); every other send settles
  at its worst case (it may have been billed), and so does a reservation a crash left. An answer with no usage, one
  whose usage passed its bound, or one reporting cache tokens stops the command. Once the command stops, no session
  starts again: the rest are listed ``unfinished``. **The cap holds over the commands that name one ledger**, each
  send within its bound (checked after every answer: one past it stops the command): a comparison is one ledger.
- **What it writes** (``--out``, ``voc-bench-run/1``, after every session, replaced whole and never through a link):
  the tree's commit, whether it had changes and the sha256 of ``RUN_CODE``'s changes (None when git cannot say),
  the tree again at the command's end (``tree_after``), the ledger and what it held at the start, whether it was
  found changed under the command (``ledger_changed``: a change takes the place of any earlier reason, the
  command's own cap too); the user it ran as and the credential files it could read; per session
  its arm, bundle, case, role, skill, model, effort, repeat, how it ended (``done`` or ``paused`` as its loop said;
  ``failed``: the arm's session gave no attempt; ``capped``: the meter refused a send; ``error``: the client failed,
  or this machine could not run the check), pass or fail and why (the case's own check: ``runner.run_case``;
  ``masked``), tokens, dollars, seconds (the session's wall time: the fixture's copy, the model and the check),
  resends and throttles; the counts by ending, passes over ``done`` sessions and over every session the arm ended;
  the spend; the unfinished; what this run can and cannot say (``limits``, from its plan and both arms' bundles).
- **``--models fake``** answers every call at once with no tool and no tokens, and builds no Bedrock client: a $0
  rehearsal that each skill builds with its tools, each fixture copies and each check runs (no tool is called).
- **Converse, uncached, by design (8.00.00).** The agents' sessions put prompt cache points and stream
  (harness/main.py ``adapter_for``: ``caching.py``, ``stream.py``); the benchmark's candidate does neither
  (``candidate.SkillCandidate`` builds the loop's ``ConverseAdapter`` with its defaults), here and in the runtime's
  benchmark step alike, and this meter holds to it: a cache point in a request, or cache tokens in an answer, stop the
  command, and the client has no ConverseStream, so a streamed send can never go unreserved. Why: the verdict compares
  two skill versions on one loop, and neither a cache point nor a stream changes what the model reads or answers (a
  stream is rebuilt into Converse's answer), so both arms are measured alike; and this meter reserves each send at its
  worst case before botocore's Converse send and settles it at that send's one answer, which a cache write (billed
  above the input rate) and a stream (its usage in its last event, none when it is cut) would not keep exact. Its
  dollars are the benchmark's own bill at uncached input, then, not what a caching agent session pays for the work.

**The checks run model-written code on this machine** (``runner.py``: not a sandbox; the check's environment is
emptied, its file system and network are not, and a process of the same user can read this command's environment).
Run a measured comparison as a user with no other checkouts and no credential files, with short-lived credentials
allowed only to call the arms' models (their bundles' skills name them; none is Fable 5.2, which the tree prices
since 7.614.00 but no arm calls) and expired after the run: a Bedrock run refuses to start while this user can
read any of ``CREDENTIAL_PATHS`` unless ``--accept-credential-files`` says so (recorded).

Exit codes: 0 every session ran (a session capped or errored alone is in the out file's ``endings``); 2 refused before
anything was sent (an argument, the credential files, a check's tool missing, a bundle, the client, the ledger, the
old bundle's file); 4 stopped (a cap, a model with no price or output cap, the model's client
failing, an answer with no usage, a bound passed, cache tokens, a ledger that failed to write or changed): the out file
says which sessions ran; any other exit is a crash (the ledger's reservations stand).

What it is not: a flow run (no board, host or repository: ``candidate.SkillCandidate``'s ports), nor a judge of which
arm is better (see ``limits``).
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import getpass
import hashlib
import json
import os
import pwd
import re
import stat
import subprocess
import sys
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Final, Self

from engineering.benchmark.candidate import SkillCandidate
from engineering.benchmark.cases import ROLE_OF, Case, CommandCheck, load_suite
from engineering.benchmark.runner import CaseResult, Tools, run_case
from engineering.runtime.caps import (DEFAULT_LONG_CONTEXT, DEFAULT_TOKEN_PRICES, LongContextPrice, TokenPrice,
                                      TokenPrices, token_usd)
from engineering.runtime.harness.converse_loop import CLAUDE_THINKING, ModelTimedOut
from engineering.runtime.harness.main import HEARTBEAT_SECONDS, bedrock_client
from engineering.runtime.harness.model_wait import ModelWait
from engineering.runtime.harness.skills import Skill, bundle_path, skill_label, skills_in
from shared.carried_values import is_count
from shared.model_quota_store import THROTTLE_CODES  # (a send answered so was refused before the model ran)
from shared.system_log_sources import ACCOUNT_ID

ARMS: Final = ('a', 'old')
RUN_SCHEMA: Final = 'voc-bench-run/1'
MAX_REPEATS: Final = 3
#: The owner's hard cap for the whole comparison (12-17 09:47): no argument raises it.
COMPARISON_CAP_USD: Final = Decimal(150)
#: A send's input tokens are at most its request's UTF-8 bytes (a token spans at least one byte), plus this margin for
#: what the service adds around them (the tool schemas' framing, the roles). Checked after every answer.
INPUT_MARGIN_TOKENS: Final = 10_000
EXIT_REFUSED: Final = 2
EXIT_STOPPED: Final = 4
#: Arm Old: the bundle as it was before the engineering model plan (the parent of train 61's 4bacbe969), and its
#: sha256 as read on 2026-12-17: anything else git answers is refused.
OLD_COMMIT: Final = 'ca7c71ccb7fa6629c47f847a8cb716ab2736a400'
OLD_BUNDLE_PATH: Final = 'voc-datalake/templates/orchestration/bundle.json'
OLD_BUNDLE_SHA256: Final = 'b5f6e5a189d043b337d2abba6903aa77c43f0b8c8bc2c5367e57060e9bbf564d'
GIT_SECONDS: Final = 60
#: The Price List's in-region (``us.``) rows are its global ones plus 10% (AmazonBedrockFoundationModels, us-west-2,
#: on-demand, read by the Mac VoC on 2026-12-17; read again on 2026-12-26 for the nine Claude models, Haiku 5.5's
#: long-context rows too: in-region 0.55 / 2.75 / 0.055 / 0.6875 against global 0.50 / 2.50 / 0.05 / 0.625): a call
#: is priced by the profile it was sent through.
US_PREMIUM: Final = Decimal('1.1')
ENDINGS: Final = ('done', 'paused', 'failed', 'capped', 'error')
#: How ``runner.run_case`` says this machine could not run a case's check (a full disk, a missing tool).
MACHINE_FAILED: Final = 'the check could not run'
_PARTS: Final = ('input', 'output', 'cache_read', 'cache_write')
#: The checkout this module is in (lambda/engineering/benchmark/drive.py under voc-datalake/).
REPOSITORY: Final = Path(__file__).resolve().parents[4]


class CapReached(Exception):
    """A send refused before it went (a cap, a model with no price or output cap), or the command stopped."""


def _in_region(price: TokenPrice) -> TokenPrice:
    """``price`` on the in-region (``us.``) profile: each part ``US_PREMIUM`` more."""
    return TokenPrice(*(getattr(price, part) * US_PREMIUM for part in _PARTS))


def comparison_prices(base: Mapping[str, TokenPrice] = DEFAULT_TOKEN_PRICES,
                      long_context: Mapping[str, LongContextPrice] = DEFAULT_LONG_CONTEXT) -> TokenPrices:
    """The tree's prices (``caps.DEFAULT_TOKEN_PRICES``, the global profiles'), and for each its in-region profile's
    (``us.``, ``US_PREMIUM`` more): only these models are priced, so only these are ever called. (8.00.00) With their
    long-context tiers (``caps.DEFAULT_LONG_CONTEXT``, shared/model_prices.py's: Haiku 5.5's, past 100,000 prompt
    tokens), each ``us.`` profile's at the same threshold and ``US_PREMIUM`` more, so a send is priced by its tier on
    either profile (``TokenPrices.for_call``)."""
    rows, tiers = dict(base), {model: tier for model, tier in long_context.items() if model in base}
    for model, price in base.items():
        if model.startswith('global.'):
            in_region = f'us.{model.removeprefix("global.")}'
            rows[in_region] = _in_region(price)
            if (tier := long_context.get(model)) is not None:
                tiers[in_region] = LongContextPrice(tier.from_tokens, _in_region(tier.price))
    return TokenPrices(rows, tiers)


def _git(repository: Path, *argv: str) -> subprocess.CompletedProcess[bytes]:
    """``git`` in ``repository`` with none of the caller's ``GIT_*`` variables, no replace objects and no fsmonitor,
    bounded in time; ``ValueError`` when it cannot run."""
    environment = {name: value for name, value in os.environ.items() if not name.startswith('GIT_')}
    environment['GIT_NO_LAZY_FETCH'] = '1'   # (a partial clone without the blob refuses, never fetches)
    try:
        argv_ = ['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', '-C', str(repository), *argv]
        return subprocess.run(argv_, capture_output=True, check=False,  # noqa: S603 — a fixed git argv, no shell
                              env=environment,
                              timeout=GIT_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f'git could not run ({type(error).__name__})') from error


def old_bundle_bytes(repository: Path) -> bytes:
    """Arm Old's bundle as git holds it in ``repository`` (``OLD_COMMIT``), held to ``OLD_BUNDLE_SHA256``;
    ``ValueError`` when git holds none or another."""
    done = _git(repository, 'show', f'{OLD_COMMIT}:{OLD_BUNDLE_PATH}')
    if done.returncode:
        raise ValueError(f'git has no {OLD_COMMIT[:9]}:{OLD_BUNDLE_PATH} in {repository} (a clone with its history '
                         'is needed)')
    if hashlib.sha256(done.stdout).hexdigest() != OLD_BUNDLE_SHA256:
        raise ValueError(f"git's {OLD_COMMIT[:9]}:{OLD_BUNDLE_PATH} is not arm Old's bundle (its sha256 differs)")
    return done.stdout


#: The code a run's numbers come from (the driver, the harness, the benchmark, the bundles): its changes are hashed.
RUN_CODE: Final = ('voc-datalake/lambda/engineering', 'voc-datalake/templates/orchestration')


#: Git's own diff of the run code, whatever the user's or the repository's settings (no external diff or textconv
#: program runs, no colour, no renames, the a/ b/ prefixes).
DIFF_ARGS: Final = ('-c', 'diff.noprefix=false', '--no-optional-locks', 'diff', '--binary', '--no-ext-diff',
                    '--no-textconv', '--no-color', '--no-renames', 'HEAD', '--')
#: An untracked file larger than this under ``RUN_CODE`` is not read: the tree's changes are then unknown.
MAX_HASHED_BYTES: Final = 16 * 1024 * 1024


def _untracked(path: Path) -> bytes | None:
    """An untracked file as git would hold it: a link's text, a regular file's bytes up to ``MAX_HASHED_BYTES``;
    None for anything else (a pipe, a device, a file too large). Opened once, never through a link and never waiting,
    and judged by what was opened (a file swapped after a look is never read past the bound)."""
    if stat.S_ISLNK(path.lstat().st_mode):
        return b'link:' + os.fsencode(os.readlink(path))
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None   # (a link put there since the look, or a file gone: not one git would hash as read)
    try:
        held = os.fstat(fd)
        if not stat.S_ISREG(held.st_mode) or held.st_size > MAX_HASHED_BYTES:
            return None
        chunks, left = [], MAX_HASHED_BYTES + 1
        while left > 0 and (chunk := os.read(fd, min(left, 1 << 20))):
            chunks.append(chunk)
            left -= len(chunk)
        body = b''.join(chunks)
        return body if len(body) <= MAX_HASHED_BYTES else None
    finally:
        os.close(fd)


def _resolved_name(path: Path) -> str:
    """``path`` by its folder's real path and its own name (the file itself not followed)."""
    return os.path.join(os.path.realpath(path.parent), path.name)


def tree_state(repository: Path, skip: Sequence[Path] = ()) -> dict[str, Any]:
    """The commit the command ran on, whether its tree had changes, and the sha256 of ``RUN_CODE``'s changes from it
    (git's own diff and its untracked files, by name and content, ``skip``, the files this command writes, left out;
    '' when there are none): None for each when git cannot say or a file cannot be read."""
    unknown = {'commit': None, 'changes': None, 'run_code_changes_sha256': None}
    try:
        head = _git(repository, 'rev-parse', 'HEAD')
        status = _git(repository, '--no-optional-locks', 'status', '--porcelain')   # (never the index's lock)
        diff = _git(repository, *DIFF_ARGS, *RUN_CODE)
        others = _git(repository, '--no-optional-locks', 'ls-files', '-z', '--others', '--exclude-standard', '--',
                      *RUN_CODE)
        tags = _git(repository, '--no-optional-locks', 'ls-files', '-z', '-v', '--', *RUN_CODE)
    except ValueError:
        return unknown
    if head.returncode or status.returncode or diff.returncode or others.returncode or tags.returncode:
        return unknown
    # (a file marked assume-unchanged (a lower-case tag) or skip-worktree (S) hides its change from diff and status)
    if any(entry[:1].islower() or entry[:1] == b'S' for entry in filter(None, tags.stdout.split(b'\0'))):
        return unknown
    mine = {_resolved_name(path) for path in skip}
    names = sorted(name for name in filter(None, others.stdout.split(b'\0'))
                   if _resolved_name(repository / os.fsdecode(name)) not in mine)
    digest = hashlib.sha256(diff.stdout)
    for name in names:
        try:
            body = _untracked(repository / os.fsdecode(name))
        except OSError:
            return unknown
        if body is None:
            return unknown
        digest.update(b'\0' + name + b'\0' + body)
    changed = bool(diff.stdout or names)
    return {'commit': head.stdout.decode().strip(), 'changes': bool(status.stdout.strip()),
            'run_code_changes_sha256': digest.hexdigest() if changed else ''}


def skills_of(body: bytes) -> dict[str, Skill]:
    """Each launchable role's skill in a bundle's bytes (``skills.skills_in``, as ``shipped_skills`` reads a file)."""
    bundle = json.loads(body)
    return skills_in(bundle) if isinstance(bundle, Mapping) else {}


#: The Converse request's fields the meter prices (the harness's: converse_loop ``_converse``), and the extra model
#: fields it knows (``model_request_fields``: the thinking and the effort); any other may change the price.
KNOWN_FIELDS: Final = frozenset({'modelId', 'messages', 'system', 'toolConfig', 'inferenceConfig',
                                 'additionalModelRequestFields'})
KNOWN_MODEL_FIELDS: Final = frozenset({*CLAUDE_THINKING, 'output_config'})


def _list(value: object) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _cache_point(request: Mapping[str, Any]) -> bool:
    """Whether a cache point is where Converse takes one: a message's content block, a system block, or a tool
    entry (never a key inside a tool's input or result, which the model or a fixture writes)."""
    tools = request.get('toolConfig')
    blocks = [*(block for message in _list(request.get('messages')) if isinstance(message, Mapping)
                for block in _list(message.get('content'))),
              *_list(request.get('system')), *_list(tools.get('tools') if isinstance(tools, Mapping) else None)]
    return any(isinstance(block, Mapping) and 'cachePoint' in block for block in blocks)


def _unpriced_fields(request: Mapping[str, Any]) -> list[str]:
    """The request's fields the meter does not price (a service tier, a latency mode, a long-context beta, a cache
    point in its messages, system or tools: a cache write is billed above the input rate; a tool entry that is no
    tool spec, an effort config with more than the effort)."""
    extra = request.get('additionalModelRequestFields') or {}
    model_fields = set(extra) if isinstance(extra, Mapping) else {'additionalModelRequestFields'}
    effort = extra.get('output_config') if isinstance(extra, Mapping) else None
    odd_effort = effort is not None and (not isinstance(effort, Mapping) or set(effort) - {'effort'})
    tools = request.get('toolConfig')
    # (a tool entry is the harness's toolSpec; any other, a provider-run tool, may be billed per use)
    entries = _list(tools.get('tools') if isinstance(tools, Mapping) else None)
    kinds = {str(key) for entry in entries for key in (entry if isinstance(entry, Mapping) else {'tool entry': None})}
    odd_tools = kinds - {'toolSpec', 'cachePoint'}
    return sorted((set(request) - KNOWN_FIELDS) | (model_fields - KNOWN_MODEL_FIELDS)
                  | ({'output_config'} if odd_effort else set()) | odd_tools
                  | ({'cachePoint'} if _cache_point(request) else set()))


_ARN: Final = re.compile(r'arn:aws[\w-]*:[^\s\'"]*')
#: What is left of an ARN cut by the runner's bound (its middle dropped): a principal and its session.
_PRINCIPAL: Final = re.compile(r'\d+:(?:assumed-role|federated-user|role|user)/[^\s\'"]*'
                               r'|(?:assumed-role|federated-user)/[^\s\'"]*')


def masked(text: str) -> str:
    """``text`` with its ARNs and account ids masked (a client's error names the caller's role, its session and
    account; the out file is shared, and records the account nowhere), and what is left of one the runner's bound
    cut when the cut falls before its principal (its account's digits, then the principal and its session); a cut
    inside the principal's name can leave its tail (the runner cuts only a reason past 1,000 characters)."""
    return ACCOUNT_ID.sub('<account>', _PRINCIPAL.sub('<principal>', _ARN.sub('<arn>', text)))


def _size(request: Mapping[str, Any]) -> int:
    return len(json.dumps(request, default=str, ensure_ascii=False).encode())


def _output_cap(request: Mapping[str, Any]) -> int | None:
    config = request.get('inferenceConfig')
    cap = config.get('maxTokens') if isinstance(config, Mapping) else None
    return cap if isinstance(cap, int) and not isinstance(cap, bool) and cap > 0 else None


def worst_call_usd(prices: TokenPrices, model: str, request: Mapping[str, Any]) -> Decimal | None:
    """The most one send of ``request`` can cost: its bytes as input tokens with ``INPUT_MARGIN_TOKENS``, and its own
    output cap (``inferenceConfig.maxTokens``), at ``model``'s price for that input (``token_usd``: its long-context
    tier's figures once that input passes the tier's threshold, so a send that could be billed past it is reserved so);
    None without an output cap."""
    cap = _output_cap(request)
    return None if cap is None else token_usd(prices, model, _size(request) + INPUT_MARGIN_TOKENS, cap)


def throttled(response: Any, caught_exception: BaseException | None) -> bool:
    """Whether a send botocore saw answered (its ``needs-retry`` event) was a throttle: refused before the model ran."""
    if caught_exception is not None or not isinstance(response, tuple) or len(response) != 2:
        return False
    http, parsed = response
    code = parsed.get('Error', {}).get('Code', '') if isinstance(parsed, Mapping) else ''
    return int(getattr(http, 'status_code', 0) or 0) == 429 or code in THROTTLE_CODES


def _amount(value: object, where: str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(f'{where}: its usd is no amount') from error
    if not amount.is_finite() or amount < 0:
        raise ValueError(f'{where}: its usd is negative or not finite')
    return amount


def spent_in(text: str, name: str = 'the ledger') -> Decimal:
    """What a ledger's lines count: each send's cost, and each reservation no call settled at its worst case;
    ``ValueError`` naming a line that does not read (torn, no kind, no id, an amount that is none, negative or not
    finite) or one that repeats a reserve or a call for a send already read (it would replace what that one counted;
    the driver writes each once)."""
    settled: dict[str, Decimal] = {}
    reserved: dict[str, Decimal] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        where = f'{name}, line {number}'
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f'{where} does not read (a torn line? mend or remove it by hand)') from error
        if not isinstance(record, dict) or record.get('kind') not in ('reserve', 'call') or not record.get('id') \
                or 'usd' not in record:
            raise ValueError(f'{where} is no ledger line (a reserve or a call, with its id and usd)')
        seen = reserved if record['kind'] == 'reserve' else settled
        if str(record['id']) in seen:   # (a second line for one send would replace what the first counted)
            raise ValueError(f'{where} repeats a {record["kind"]} for one send')
        seen[str(record['id'])] = _amount(record['usd'], where)
    return sum(settled.values(), Decimal(0)) + sum(
        (amount for send, amount in reserved.items() if send not in settled), Decimal(0))


@dataclass
class Ledger:
    """The comparison's spend in ``path``, held by this command (``open``: an exclusive lock on the file itself)."""

    path: Path
    cap_usd: Decimal
    total_cap_usd: Decimal
    fd: int
    size: int
    before: Decimal = Decimal(0)
    spent: Decimal = Decimal(0)
    outstanding: dict[str, Decimal] = field(default_factory=dict)
    refused: str = ''
    #: The ledger was found changed under this command (said apart from the first reason).
    ledger_changed: bool = False
    #: A write of this command's failed: its bytes may be in the file, past what it knows, and only what it knows is
    #: compared from then on (so a change past them is not seen; the command has stopped, and a resume reads the
    #: file's tail by hand), and its own count (``total``) is its view, which may differ from the file's.
    write_failed: bool = False
    #: The sha256 of every byte this command read at the open and wrote since: the file must still hold them.
    known: Any = field(default_factory=hashlib.sha256, repr=False)

    @classmethod
    def open(cls, path: Path, cap_usd: Decimal, total_cap_usd: Decimal, *, new: bool) -> Ledger:
        """The ledger, held: ``ValueError`` when another command holds it, when it is missing (and not ``new``) or
        exists (and ``new``), when its folder cannot be written, or when a line of it does not read."""
        resolved = path.resolve()
        flags = os.O_RDWR | os.O_APPEND | (os.O_CREAT | os.O_EXCL if new else 0)
        try:
            fd = os.open(resolved, flags, 0o600)
        except FileExistsError as error:
            raise ValueError(f'the ledger {path} exists (drop --new-ledger)') from error
        except FileNotFoundError as error:
            raise ValueError(f'the ledger {path} does not exist (--new-ledger starts one)') from error
        except OSError as error:
            raise ValueError(f'the ledger {path} cannot be opened ({type(error).__name__})') from error
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            os.close(fd)
            raise ValueError(f'the ledger {path} is in use by another command') from error
        try:
            body = _read_all(fd)   # (through the locked descriptor: the file held, whatever its name now)
            before = spent_in(body.decode('utf-8'), f'the ledger {path}')
        except UnicodeDecodeError as error:
            os.close(fd)
            raise ValueError(f'the ledger {path} is not text') from error
        except OSError as error:
            os.close(fd)
            raise ValueError(f'the ledger {path} cannot be read ({type(error).__name__})') from error
        except ValueError:
            os.close(fd)
            raise
        ledger = cls(resolved, cap_usd, total_cap_usd, fd, len(body), before=before)
        ledger.known.update(body)
        return ledger

    def close(self) -> None:
        os.close(self.fd)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @property
    def total(self) -> Decimal:
        return self.before + self.spent + sum(self.outstanding.values(), Decimal(0))

    def changed(self) -> bool:
        """Whether the file is not what this command read and wrote: its size, its bytes (an edit in place of the same
        size too), or another file at its path; a file that cannot be read counts as changed."""
        try:
            held = os.fstat(self.fd)
            named = os.stat(self.path)
            body = _read_all(self.fd)
        except OSError:
            return True
        # (after a failed write of its own, the bytes past what it knows are that write's: only those it knows count)
        mine = body[:self.size] if self.write_failed and held.st_size >= self.size else body
        return ((held.st_size != self.size and not self.write_failed) or held.st_size < self.size
                or (named.st_dev, named.st_ino) != (held.st_dev, held.st_ino)
                or hashlib.sha256(mine).hexdigest() != self.known.hexdigest())

    def verify(self) -> None:
        """The command stopped when the ledger changed under it (checked before every write and at the end: a check's
        code runs as the same user after each session's last write)."""
        if self.changed():
            self._changed()

    def _changed(self) -> None:
        """The change, said apart: it takes the place of any earlier reason, the command's own cap too (nothing after
        it is trusted)."""
        self.ledger_changed = True
        self.refused = 'the ledger changed under this command: its spend can no longer be trusted'

    def stop(self, reason: str) -> None:
        if not self.refused:
            self.refused = reason

    def reserve(self, bound: Decimal | None, label: Mapping[str, Any]) -> str:
        """The send's reservation (its id), written before it goes; ``CapReached`` instead when ``bound`` (None: no
        price or no output cap) would take this command past its cap or the ledger past the comparison's, or when the
        command stopped (every later send too)."""
        if bound is None:
            self.stop('a call to a model with no price or no output cap, never sent: the ledger could not bound it')
        elif (mine := self.spent + sum(self.outstanding.values(), Decimal(0))) + bound > self.cap_usd:
            self.stop(f"this command's cap: ${mine:.2f} spent or reserved of ${self.cap_usd:.2f}, the next send may "
                      f'cost ${bound:.2f}')
        elif self.total + bound > self.total_cap_usd:
            self.stop(f"the comparison's cap: ${self.total:.2f} spent or reserved of ${self.total_cap_usd:.2f}, the "
                      f'next send may cost ${bound:.2f}')
        if self.refused or bound is None:
            raise CapReached(self.refused)
        send = uuid.uuid4().hex
        self._write({**label, 'kind': 'reserve', 'id': send, 'usd': str(bound)})
        self.outstanding[send] = bound
        return send

    def settle(self, send: str, usd: Decimal, entry: Mapping[str, Any]) -> bool:
        """``send``'s cost, settling its reservation (whether it did); a write that fails stops the command (its
        reservation, on disk, counts at the worst case)."""
        try:
            self._write({**entry, 'kind': 'call', 'id': send, 'usd': str(usd)})
        except (OSError, CapReached):
            return False
        self.spent += usd
        self.outstanding.pop(send, None)
        return True

    def _write(self, line: Mapping[str, Any]) -> None:
        """One line appended and synced; ``CapReached`` when the file changed under this command (``changed``),
        ``OSError`` when it cannot be written (each stops the command)."""
        if self.write_failed:   # (its bytes may sit past what it knows: nothing is appended after them)
            raise CapReached(self.refused)
        if self.changed():
            self._changed()
            raise CapReached(self.refused)
        body = (json.dumps(line) + '\n').encode()
        try:
            _write_all(self.fd, body)
            _sync(self.fd)
        except OSError as error:
            self.write_failed = True
            self.stop(f'the ledger could not be written ({type(error).__name__}): its reservations count')
            raise
        self.size += len(body)
        self.known.update(body)


def _read_all(fd: int) -> bytes:
    """Every byte of the file ``fd`` holds, from its start."""
    size, chunks, at = os.fstat(fd).st_size, [], 0
    while at < size:
        chunk = os.pread(fd, size - at, at)
        if not chunk:
            break
        chunks.append(chunk)
        at += len(chunk)
    return b''.join(chunks)


def _write_all(fd: int, body: bytes) -> None:
    """Every byte of ``body`` written to ``fd`` (a short write goes on from where it stopped; none at all is
    ``OSError``)."""
    view = memoryview(body)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise OSError('a write wrote nothing')
        view = view[written:]


def _fresh(path: Path, body: bytes, mode: int = 0o600) -> None:
    """``body`` as ``path``'s whole content, in a file of its own: the name unlinked first (a link there, to the
    ledger or anything else, is only a name), then made anew, never through a link, readable by its user alone (the
    out file and the old arm's bundle are the operator's)."""
    with contextlib.suppress(FileNotFoundError):
        path.unlink()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        _write_all(fd, body)
    finally:
        os.close(fd)


def _sync(fd: int) -> None:
    """The file's writes on its disk: ``F_FULLFSYNC`` where it exists (macOS: ``fsync`` stops at the drive's cache),
    else ``fsync``."""
    full = getattr(fcntl, 'F_FULLFSYNC', None)
    if full is not None:
        with contextlib.suppress(OSError):   # (a file system without it: fsync, as everywhere else)
            fcntl.fcntl(fd, full)
            return
    os.fsync(fd)


@dataclass
class Call:
    """One Converse call's sends: each reservation's id, and those answered as a throttle."""

    ledger: Ledger
    bound: Decimal
    label: Mapping[str, Any]
    ids: list[str]
    throttled: set[str] = field(default_factory=set)
    sends: int = 0


@dataclass
class Sends:
    """botocore's sends of the client's Converse calls: each send after a call's first reserved before it goes
    (``before-send``: refused there when it would pass a cap, so it never goes), each answered as a throttle marked
    (``needs-retry``)."""

    current: Call | None = None

    def watch(self, client: Any) -> Any:
        """``client`` with both handlers on its Converse sends."""
        client.meta.events.register('before-send.bedrock-runtime.Converse', self._sending)
        client.meta.events.register('needs-retry.bedrock-runtime.Converse', self._answered)
        return client

    def _sending(self, **_: Any) -> None:
        call = self.current
        if call is None:   # (a send outside the meter: never unreserved)
            raise CapReached('a Converse send outside the meter, refused')
        call.sends += 1
        if call.sends > 1:   # (the first send's reservation is the call's own: Metered.converse)
            call.ids.append(call.ledger.reserve(call.bound, call.label))

    def _answered(self, response: Any = None, caught_exception: BaseException | None = None, **_: Any) -> None:
        call = self.current
        if call is not None and call.ids and throttled(response, caught_exception):
            call.throttled.add(call.ids[-1])


@dataclass
class Metered:
    """A Converse client whose every send is reserved on the ledger before it goes and settled after (``label``: the
    session's case, arm and repeat; ``sends``: botocore's sends, Bedrock's client only)."""

    client: Any
    ledger: Ledger
    prices: TokenPrices
    label: Mapping[str, Any]
    sends: Sends | None = None
    usd: Decimal = Decimal(0)
    tokens_in: int = 0
    tokens_out: int = 0
    resent: int = 0
    throttles: int = 0
    capped: bool = False
    errored: str = ''

    def converse(self, **request: Any) -> dict[str, Any]:
        model = str(request.get('modelId', ''))
        unknown = _unpriced_fields(request)
        if unknown:   # (a field that may change the price, which the rows do not hold: never sent)
            self.capped = True
            self.ledger.stop(f'a request field the meter does not price ({", ".join(unknown)}), never sent')
            raise CapReached(self.ledger.refused)
        # (its worst case priced by its model's long-context tier, 8.00.00: a send whose bytes and margin pass the
        # tier's threshold is reserved at the tier's figures; a model with no row would be priced at the dearest
        # listed, which may be below its own: never sent)
        bound = worst_call_usd(self.prices, model, request) if model in self.prices.prices else None
        try:
            first = self.ledger.reserve(bound, self.label)
        except (CapReached, OSError):
            self.capped = True
            raise
        call = Call(self.ledger, bound or Decimal(0), self.label, [first])
        entry = {**self.label, 'at': datetime.now(UTC).isoformat(timespec='seconds'), 'model': model}
        if self.sends is not None:
            self.sends.current = call
        try:
            answer = self.client.converse(**request)
        except BaseException as error:
            if isinstance(error, CapReached) or self.ledger.refused:
                self.capped = True   # (a cap, or the ledger failing to write: the meter's, never the arm's)
            elif isinstance(error, ModelTimedOut):
                pass   # (the model gave no answer in the harness's read timeout: the arm's own slowness, its session
                # failed by the runner, as in a run; the command goes on)
            else:
                # (the client failed: its credentials, its access, a fault after its retries: not the arm's; the
                # command stops, so no later session fails the same way)
                self.errored = type(error).__name__
                self.ledger.stop(f'the model call failed ({self.errored}): the command stops')
            # (Bedrock's client failed before its first send, e.g. its credentials: nothing went; else each send
            # whose outcome was unseen, a timeout or a crash, at its worst case)
            unsent = self.sends is not None and call.sends == 0
            for send in call.ids:
                usd = Decimal(0) if unsent or send in call.throttled else call.bound
                self._settle(send, usd, {**entry, 'failed': type(error).__name__, **({'unsent': True} if unsent
                                                                                       else {})})
            self._count(call)
            raise
        finally:
            if self.sends is not None:
                self.sends.current = None
        *resent, last = call.ids
        for send in resent:
            self._settle(send, Decimal(0) if send in call.throttled else call.bound, {**entry, 'resent': True})
        usd, tokens = self._answered(answer, request, model, call.bound)
        self._settle(last, usd, entry | tokens)
        self._count(call)
        if self.ledger.refused:   # (the meter stopped on this answer or its ledger: the meter's, never the arm's)
            self.capped = True
        return answer

    def _count(self, call: Call) -> None:
        self.resent += max(0, len(call.ids) - 1)
        self.throttles += len(call.throttled)

    def _answered(self, answer: object, request: Mapping[str, Any], model: str,
                  bound: Decimal) -> tuple[Decimal, dict[str, int]]:
        """What the answering send cost (``token_usd``: by its model's long-context tier on its measured input, which
        holds the whole prompt since the meter refuses every cache point), and its tokens; the command stopped when its
        usage is missing or not counts, passed the bound (at its usage, past the bound), or reports cache tokens (at
        its worst case at least)."""
        usage = answer.get('usage') if isinstance(answer, Mapping) else None
        counts = usage if isinstance(usage, Mapping) else {}
        tokens_in, tokens_out = counts.get('inputTokens'), counts.get('outputTokens')
        if not (is_count(tokens_in) and is_count(tokens_out)):
            self.ledger.stop('an answer with no usage: counted at its worst case, and the command stops')
            return bound, {}
        caches = [counts[name] for name in ('cacheReadInputTokens', 'cacheWriteInputTokens') if name in counts]
        usd = token_usd(self.prices, model, tokens_in, tokens_out)
        # (a cache count, or one that is no count at all, is a price the meter does not hold: fail closed)
        if any(not is_count(cache) or cache for cache in caches):
            self.ledger.stop(f'an answer reported cache tokens ({caches}), which the meter does not price: counted at '
                             'its worst case, and the command stops')
            usd = max(usd, bound)
        if tokens_in > _size(request) + INPUT_MARGIN_TOKENS or tokens_out > (_output_cap(request) or 0):
            self.ledger.stop(f'an answer used {tokens_in} in and {tokens_out} out, past its worst case: the bound '
                             'failed, and the command stops')
        self.tokens_in += tokens_in
        self.tokens_out += tokens_out
        return usd, {'tokens_in': tokens_in, 'tokens_out': tokens_out}

    def _settle(self, send: str, usd: Decimal, entry: Mapping[str, Any]) -> None:
        """``send`` settled at ``usd``; the session counts it at its worst case when the write failed (as the
        ledger does: its reservation stands)."""
        self.usd += usd if self.ledger.settle(send, usd, entry) else self.ledger.outstanding.get(send, usd)

    def ending(self, result: CaseResult) -> str:
        """How its session ended: ``capped`` (the meter refused a send, or its ledger failed), ``error`` (the model's
        client failed, or this machine could not run the check: never the arm's), ``failed`` (the arm's session gave
        no attempt: its loop or its model failed), else its loop's own (``done``, ``paused``)."""
        if self.capped:
            return 'capped'
        if self.errored or result.why.startswith(MACHINE_FAILED):
            return 'error'
        return result.ending if result.ending in ('done', 'paused') else 'failed'


class FakeModel:
    """``--models fake``: every call answered at once, with no tool and no tokens."""

    def converse(self, **_request: Any) -> dict[str, Any]:
        return {'output': {'message': {'role': 'assistant', 'content': [{'text': 'no change (a rehearsal)'}]}},
                'stopReason': 'end_turn', 'usage': {'inputTokens': 0, 'outputTokens': 0}}


def bedrock(region: str) -> Any:
    """The harness's own Bedrock client (``main.bedrock_client``: its retries, its read timeout, never a resend after
    one) in ``region``; the profile is the environment's."""
    return bedrock_client(region, ModelWait(after=HEARTBEAT_SECONDS))


@dataclass
class Session:
    """What one session (a case, a repeat) answered, with its arm and the bundle its skill came from."""

    arm: str
    bundle: str
    bundle_sha256: str
    case: str
    role: str
    skill: str
    model: str
    effort: str
    repeat: int
    ending: str
    passed: bool
    why: str
    tokens_in: int
    tokens_out: int
    usd: Decimal
    seconds: float
    #: Its calls' resends and throttles (botocore's: a throttled arm is slower for the account, not for its skill).
    resent: int = 0
    throttles: int = 0


@dataclass
class Plan:
    """One command's sessions: an arm's skills on its cases, ``repeats`` times, through ``client``."""

    arm: str
    bundle: str
    bundle_sha256: str
    cases: tuple[Case, ...]
    repeats: int
    ledger: Ledger
    client: Any
    sends: Sends | None = None
    prices: TokenPrices = field(default_factory=comparison_prices)
    tools: Tools | None = None
    region: str = ''
    #: The run went on with credential files this user can read (``--accept-credential-files``).
    accepted_credential_files: bool = False


def run(plan: Plan, skills: Mapping[str, Skill], say: Callable[[str], None],
        written: Callable[[list[Session], list[str]], None] = lambda _sessions, _left: None,
        ) -> tuple[list[Session], list[str]]:
    """Every case of ``plan`` ``repeats`` times, in turn (``written`` after each): the sessions, and the
    ``case#repeat`` left once the command stopped."""
    sessions: list[Session] = []
    left: list[str] = []
    found = plan.tools or Tools.installed()
    for repeat in range(1, plan.repeats + 1):
        for case in plan.cases:
            if plan.ledger.refused:
                left.append(f'{case.id}#{repeat}')
                continue
            skill = skills[ROLE_OF[case.kind]]
            metered = Metered(plan.client, plan.ledger, plan.prices, {'arm': plan.arm, 'case': case.id,
                                                                     'repeat': repeat}, plan.sends)
            candidate = SkillCandidate(skill, lambda _view, client=metered: client)
            started = time.monotonic()
            result = run_case(case, candidate, found)
            # (the meter's own count and the driver's own clock: a session that raised answers no attempt, so the
            # runner counts no tokens and no time for it)
            session = Session(arm=plan.arm, bundle=plan.bundle, bundle_sha256=plan.bundle_sha256, case=case.id,
                              role=ROLE_OF[case.kind], skill=skill_label(skill.name, skill.version), model=skill.model,
                              effort=skill.effort or '', repeat=repeat, ending=metered.ending(result),
                              passed=result.passed, why=masked(result.why), tokens_in=metered.tokens_in,
                              tokens_out=metered.tokens_out, usd=metered.usd,
                              seconds=round(time.monotonic() - started, 1), resent=metered.resent,
                              throttles=metered.throttles)
            sessions.append(session)
            written(sessions, left)
            say(f'{plan.arm} {case.id}#{repeat} {session.skill} {session.model}: {session.ending}, '
                f'{"pass" if session.passed else "fail"}, ${session.usd:.2f} (ledger ${plan.ledger.total:.2f})')
    return sessions, left


def tally(sessions: Sequence[Session]) -> tuple[dict[str, int], str, str]:
    """The sessions by ending; the passes over the ``done`` ones; and the passes over every session that ended by the
    arm (done, paused or failed: its model ran out of turns or input, or failed), never a capped or errored one."""
    endings = {ending: sum(session.ending == ending for session in sessions) for ending in ENDINGS}
    ran = [session for session in sessions if session.ending in ('done', 'paused', 'failed')]
    return (endings, f'{sum(s.passed for s in sessions if s.ending == "done")}/{endings["done"]}',
            f'{sum(s.passed for s in ran)}/{len(ran)}')


def _seat(skill: Skill) -> str:
    return f'{skill_label(skill.name, skill.version)} on {skill.model} at {skill.effort or "its default effort"}'


#: What a role's skill holds besides its words (``Skill``'s fields a comparison names).
_SKILL_PARTS: Final = ('model', 'effort', 'harness', 'tool_policy')


def _listed(words: Sequence[str]) -> str:
    return words[0] if len(words) == 1 else f'{", ".join(words[:-1])} and {words[-1]}'


def _differences(mine: Skill, theirs: Skill) -> str:
    parts = [part.replace('_', ' ') for part in _SKILL_PARTS if getattr(mine, part) != getattr(theirs, part)]
    text = (mine.instructions, mine.examples) != (theirs.instructions, theirs.examples)
    if not parts:
        return 'the same model, effort, harness and tools: the skill text differs' if text else 'the same skill'
    differ = f'its {_listed(parts)} {"differs" if len(parts) == 1 else "differ"}'
    return f'{differ}, and the skill text' if text else differ


def limits(plan: Plan, skills: Mapping[str, Skill], other: Mapping[str, Skill] | None) -> str:
    """What this run can and cannot say, from its own plan and both arms' bundles (``other``: the other arm's skills;
    None when they could not be read)."""
    roles = sorted({ROLE_OF[case.kind] for case in plan.cases})
    reviews = [case.id for case in plan.cases if case.kind == 'review']
    lines = [(f'This run: arm {plan.arm}, {len(plan.cases)} case(s) x {plan.repeats} repeat(s) ({len(reviews)} '
              f'review case(s){": " + ", ".join(reviews) if reviews else ""}).')]
    for role in roles:
        mine, theirs = skills[role], (other or {}).get(role)
        if theirs is None:
            lines.append(f'{role}: {_seat(mine)}; the other arm\'s could not be read.')
        else:
            lines.append(f"{role}: {_seat(mine)}; the other arm's: {_seat(theirs)} ({_differences(mine, theirs)}).")
    sessions = len(plan.cases) * plan.repeats
    lines.append(f'At most {sessions} session(s) for this arm, {len(reviews)} of them per repeat on a review case: no '
                 'statistics are computed, and a difference of one or two passes between the arms is within the '
                 'spread of runs this small; this is not a judge of which arm is better.')
    lines.append('Only the fixer, builder and PR reviewer run on the benchmark: the coordinator, hunter, commit '
                 "reviewer, final go and committer, whose model or effort the plan moved, and arm A's new plan "
                 "reviewer, get no Old-against-A comparison at all: the flows run arm A only and check them. "
                 'Passes are given over done sessions and over every session the arm ended (done, paused or failed: '
                 'its model ran out of turns or input, timed out, or failed); a capped or errored session is not '
                 "counted as the arm's (the command stopped on an error: read stopped). Compare the arms case by case "
                 "on the cases both finished. Seconds are each session's wall time on this machine at that hour (the "
                 "fixture's copy, the model's latency, the check): no fair speed comparison of the skills. Arm Old "
                 "runs with the tree's platform rules. The checks ran model-written code on the machine that ran this "
                 "(not a sandbox). The dollars are each answer's usage at the listed prices (the global rows as read "
                 f'for us-west-2; this run sent to {plan.region or "no region"}) and every unanswered send at its '
                 "worst case, not the bill: compare the ledger with the account's bill after each run. A "
                 "session's dollars mix the two (its resends and a timed-out call are worst cases), and a capped or "
                 "errored session's are what it spent before the stop, less than its case would cost: no "
                 'projection from them. This command lets no send take its own spend past '
                 f'${plan.ledger.cap_usd:.2f} or the ledger past ${plan.ledger.total_cap_usd:.2f}, and no command '
                 f'past ${COMPARISON_CAP_USD:.2f}, while each '
                 'answer stays within its bound (checked after every answer: one past it stops the command, and '
                 'stopped says so). The checks\' model-written code runs as this user and can read this command\'s '
                 'environment, its credentials too: an AWS call it made with them is outside the ledger, and only '
                 "the account's bill shows it. The tree's record (its commit and the changes to the run's code, "
                 'at the start and the end) is what git shows, evidence and no guard: that code, running as this '
                 'user, can change what git shows.')
    if plan.accepted_credential_files:
        lines.append('This run went on with credential files its user can read (--accept-credential-files): '
                     'the checks could use those too.')
    return ' '.join(lines)


def _usd(text: str) -> Decimal:
    """An amount in USD (argparse's type: a refusal, never a traceback)."""
    try:
        amount = Decimal(text)
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError(f'{text!r} is no amount') from error
    if not amount.is_finite():
        raise argparse.ArgumentTypeError(f'{text!r} is not a finite amount')
    return amount


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog='python -m engineering.benchmark.drive',
                                     description='An arm on the benchmark, its spend measured and capped. The checks '
                                                 'run model-written code on this machine: run it as a user with no '
                                                 'other checkouts and no credential files, with short-lived '
                                                 'credentials allowed only to call the priced models, and not on a '
                                                 'machine whose instance role can call Bedrock (any process there '
                                                 'can take its credentials).')
    parser.add_argument('--arm', choices=ARMS, required=True,
                        help=f"a: the tree's bundle; old: {OLD_COMMIT[:9]}:{OLD_BUNDLE_PATH}, read from git")
    parser.add_argument('--cases', default='', help='case ids, comma-separated (default: every case of the suite)')
    parser.add_argument('--repeats', type=int, default=1, help=f'each case 1-{MAX_REPEATS} times (default 1)')
    parser.add_argument('--models', choices=('bedrock', 'fake'), default='bedrock',
                        help="bedrock (needs --region; the profile is the environment's) or fake ($0, no client)")
    parser.add_argument('--region', default='', help='the Bedrock region (with --models bedrock)')
    parser.add_argument('--ledger', type=Path, required=True,
                        help="the comparison's ledger: every command of one comparison names the same file; the "
                             'total cap holds over the commands that name it')
    parser.add_argument('--new-ledger', action='store_true', help='start the ledger (it must not exist yet)')
    parser.add_argument('--accept-credential-files', action='store_true',
                        help='run on Bedrock although this user can read credential files the checks could read too '
                             '(recorded in the out file)')
    parser.add_argument('--cap-usd', type=_usd, required=True, help="this command's cap, in USD")
    parser.add_argument('--total-cap-usd', type=_usd, default=COMPARISON_CAP_USD,
                        help=f"the ledger's cap, in USD (at most {COMPARISON_CAP_USD}, the default)")
    parser.add_argument('--out', type=Path, required=True, help="the run's results (voc-bench-run/1)")
    return parser.parse_args(argv)


#: What a check's model-written code could read as this user, under its home (a measured run refuses while any can be).
CREDENTIAL_PATHS: Final = ('.aws/credentials', '.aws/config', '.aws/sso/cache', '.aws/cli/cache', '.aws/login/cache',
                            '.ssh', '.config/quick-apps', '.config/gh/hosts.yml', '.git-credentials', '.netrc',
                            '.config/git/credentials', '.midway', '.claude/.credentials.json')


#: The variables that name an AWS credentials, config or token file outside the home.
CREDENTIAL_VARIABLES: Final = ('AWS_SHARED_CREDENTIALS_FILE', 'AWS_CONFIG_FILE', 'AWS_WEB_IDENTITY_TOKEN_FILE',
                               'AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE')


def password_home() -> Path:
    """This user's home as the password database says (what a check's emptied environment falls back to)."""
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def credential_files() -> list[str]:
    """The credential files and folders this user can read: ``CREDENTIAL_PATHS`` under ``$HOME`` and the password
    database's home, the files ``CREDENTIAL_VARIABLES`` name, and git's credential helper when one is set (on a Mac
    usually the Keychain, which no file shows). Of these only, not every place a credential can be: an instance role
    answers on any EC2 machine (said in ``--help``)."""
    roots = sorted({Path.home(), password_home()})
    found = sorted({f'~/{name}' if len(roots) == 1 else f'{root}/{name}' for root in roots for name in CREDENTIAL_PATHS
                    if (root / name).exists() and os.access(root / name, os.R_OK)})
    found += [f'${name}' for name in CREDENTIAL_VARIABLES
              if os.environ.get(name) and os.access(os.environ[name], os.R_OK)]
    return [*found, 'git credentials (a helper, or a token in its settings)'] if _git_helper() else found


def _git_helper() -> bool:
    """Whether git names a credential helper for this checkout, for every URL or for one (``credential.<url>.helper``,
    as a forge's command line sets it up), or holds a token in its settings (a remote's URL or a URL rewrite with a
    user over http or https, an extra HTTP header, for one URL or all; any such value counts, a later empty one
    too). For the helpers, per setting the last value decides, an empty one resetting it (stricter than git, which
    lets an empty generic helper reset a URL's too); a setting git cannot be asked about counts as set."""
    try:
        helpers = _git(REPOSITORY, 'config', '--get-regexp', r'^credential\..*helper$')
        tokens = _git(REPOSITORY, 'config', '--get-regexp',
                      r'^(url\..*\.(push)?insteadof|http\.(.*\.)?extraheader|remote\..*\.(push)?url)$')
    except ValueError:
        return True
    if helpers.returncode not in (0, 1) or tokens.returncode not in (0, 1):   # (1: none set)
        return True
    left: dict[bytes, bool] = {}
    for line in helpers.stdout.splitlines():   # (in git's order: system, global, then the repository's)
        name, _space, value = line.partition(b' ')
        left[name] = bool(value.strip())
    in_settings = any(re.search(rb'(?i)https?://[^/\s@]+@', line) or (line.partition(b' ')[0].endswith(b'.extraheader')
                                                             and line.partition(b' ')[2].strip())
                      for line in tokens.stdout.splitlines())
    return any(left.values()) or bool(in_settings)


def _old_bundle_file(out: Path) -> Path:
    return out.with_name(f'{out.stem}.old-bundle.json')


def _refused(arguments: argparse.Namespace) -> str:
    if not 1 <= arguments.repeats <= MAX_REPEATS:
        return f'--repeats is 1-{MAX_REPEATS}'
    if not Decimal(0) < arguments.total_cap_usd <= COMPARISON_CAP_USD:
        return f"--total-cap-usd is above 0 and at most {COMPARISON_CAP_USD} (the comparison's cap)"
    if not Decimal(0) < arguments.cap_usd <= arguments.total_cap_usd:
        return '--cap-usd is above 0 and at most --total-cap-usd'
    if arguments.models == 'bedrock' and not arguments.region:
        return '--models bedrock needs --region'
    readable = credential_files()
    if arguments.models == 'bedrock' and readable and not arguments.accept_credential_files:
        return (f'the checks run model-written code as this user, who can read {", ".join(readable)}: run as a user '
                'without them, or pass --accept-credential-files')
    return _refused_path(arguments)


def _refused_path(arguments: argparse.Namespace) -> str:
    """Why ``--out`` or ``--ledger`` cannot be written as asked ('' when they can)."""
    if arguments.out.is_dir():
        return f'--out {arguments.out} is a folder'
    for flag, folder in (('--out', arguments.out.parent), ('--ledger', arguments.ledger.parent)):
        if not (folder.is_dir() and os.access(folder, os.W_OK)):
            return f"{flag}'s folder {folder} is not a folder this command may write"
    if any(_same(arguments.ledger, path) for path in _written(arguments.out)):
        return '--out (or a file the command writes beside it) would overwrite the ledger'
    return ''


def _written(out: Path) -> tuple[Path, ...]:
    """The files a command writes besides the ledger: its out file, that file's ``.partial``, the old bundle."""
    return out, _partial(out), _old_bundle_file(out)


def _partial(out: Path) -> Path:
    return out.with_name(f'{out.name}.partial')


def _same(one: Path, other: Path) -> bool:
    """Whether two paths name one file: by resolved path, and when both exist by the file itself (a hard link)."""
    if one.resolve() == other.resolve():
        return True
    try:
        return one.exists() and other.exists() and os.path.samefile(one, other)
    except OSError:
        return True   # (cannot tell: treated as the same, so refused)


@dataclass
class Arms:
    """The arm's bundle bytes and skills, and the other arm's skills: for arm a, None when Old's could not be read
    from git (the limits say so); for arm old, the tree's bundle, which must read (else the run is refused)."""

    bundle: Path
    body: bytes
    skills: dict[str, Skill]
    other: dict[str, Skill] | None


def _arms(arguments: argparse.Namespace, cases: Sequence[Case]) -> Arms:
    """``ValueError`` when the arm's bundle cannot be read, or a case's role has no skill there or its kind none."""
    tree = bundle_path().resolve()
    if arguments.arm == 'a':
        body = tree.read_bytes()
        try:
            other: dict[str, Skill] | None = skills_of(old_bundle_bytes(REPOSITORY))
        except ValueError:
            other = None
        bundle = tree
    else:
        body = old_bundle_bytes(REPOSITORY)
        other, bundle = skills_of(tree.read_bytes()), _old_bundle_file(arguments.out)
    skills = skills_of(body)
    kinds = sorted({case.kind for case in cases} - set(ROLE_OF))
    if kinds:
        raise ValueError(f'no role runs a case of kind {", ".join(kinds)}')
    missing = sorted({ROLE_OF[case.kind] for case in cases} - set(skills))
    if missing:
        raise ValueError(f'the bundle has no skill for {", ".join(missing)}')
    return Arms(bundle, body, skills, other)


def _shown(path: Path) -> str:
    """``path`` as the repository names it when it is the repository's, else as it is."""
    try:
        return str(path.resolve().relative_to(REPOSITORY))
    except ValueError:
        return str(path)


def main(argv: Sequence[str] | None = None, *, client: Any = None, cases: Sequence[Case] | None = None,
         tools: Tools | None = None, say: Callable[[str], None] = print) -> int:
    """The command (``client``, ``cases`` and ``tools``: a test's, else Bedrock or the fake, the suite, this
    machine's)."""
    arguments = _parse(sys.argv[1:] if argv is None else argv)
    refused = _refused(arguments)
    try:
        suite = tuple(cases) if cases is not None else load_suite()
    except (ValueError, OSError) as error:   # (BenchmarkError is a ValueError)
        say(f'refused: the suite does not load ({error})')
        return EXIT_REFUSED
    wanted = [name.strip() for name in arguments.cases.split(',') if name.strip()]
    unknown = sorted(set(wanted) - {case.id for case in suite})
    chosen = tuple(case for case in suite if not wanted or case.id in wanted)
    if refused or unknown:
        say(f'refused: {refused or "no case " + ", ".join(unknown)}')
        return EXIT_REFUSED
    try:   # (everything before the first send: a refusal here sent nothing)
        _tools_for(chosen, tools or Tools.installed())
        arms = _arms(arguments, chosen)
        model, sends = _client(arguments, client)
        ledger = Ledger.open(arguments.ledger, arguments.cap_usd, arguments.total_cap_usd, new=arguments.new_ledger)
    except (ValueError, OSError) as error:
        say(f'refused: {error}')
        return EXIT_REFUSED
    with ledger:
        if arguments.arm == 'old':   # (the bytes that run, written for the record once the ledger is held)
            try:
                _fresh(arms.bundle, arms.body)
            except OSError as error:
                started = ' (the ledger was started, and holds nothing: run again without --new-ledger)' \
                    if arguments.new_ledger else ''
                say(f'refused: the old bundle could not be written beside --out ({type(error).__name__}){started}')
                return EXIT_REFUSED
        return _run(arguments, ledger, arms, chosen, (model, sends), tools, say)


def _tools_for(cases: Sequence[Case], tools: Tools) -> None:
    """``ValueError`` naming each program a chosen case's check needs that this machine has not (git, and the check's
    own): a session nobody can judge is never paid for."""
    needed = sorted({name for case in cases if isinstance(case.check, CommandCheck)
                     for name in ('git', case.check.argv[0])
                     if not (tools.git if name == 'git' else tools.path(name))})
    if needed:
        raise ValueError(f'this machine has no {", ".join(needed)}, which the chosen cases\' checks need')


def _client(arguments: argparse.Namespace, client: Any) -> tuple[Any, Sends | None]:
    """The model client (a test's, the fake, or Bedrock's with its sends watched); ``ValueError`` when Bedrock's
    cannot be built."""
    if client is not None:
        return client, None
    if arguments.models == 'fake':
        return FakeModel(), None
    sends = Sends()
    try:
        return sends.watch(bedrock(arguments.region)), sends
    except Exception as error:   # botocore's own errors (no region, no profile) refused by kind
        raise ValueError(f"Bedrock's client could not be built ({type(error).__name__})") from error


def _run(arguments: argparse.Namespace, ledger: Ledger, arms: Arms, cases: tuple[Case, ...],
         client: tuple[Any, Sends | None], tools: Tools | None, say: Callable[[str], None]) -> int:
    model, sends = client
    digest = hashlib.sha256(arms.body).hexdigest()
    plan = Plan(arguments.arm, _shown(arms.bundle), digest, cases, arguments.repeats, ledger, model, sends=sends,
                tools=tools, region=arguments.region, accepted_credential_files=arguments.accept_credential_files)
    started = datetime.now(UTC).isoformat(timespec='seconds')
    clock = time.monotonic()
    tree = tree_state(REPOSITORY, skip=(*_written(arguments.out), arguments.ledger))
    head = {'schema': RUN_SCHEMA, 'tree': tree, 'arm': plan.arm, 'bundle': plan.bundle,
            'bundle_sha256': digest, 'old_bundle': f'{OLD_COMMIT}:{OLD_BUNDLE_PATH}' if plan.arm == 'old' else '',
            'models': arguments.models, 'region': arguments.region, 'user': getpass.getuser(),
            'credentials_checked': {'homes': [str(home) for home in sorted({Path.home(), password_home()})],
                                    'paths': list(CREDENTIAL_PATHS),
                                    'variables': [f'${name}' for name in CREDENTIAL_VARIABLES],
                                    'git': 'credential.helper, credential.<url>.helper, and a user in an http(s) '
                                           'URL of remote.<name>.(push)url or url.<base>.(push)insteadOf, '
                                           'http.(<url>.)extraHeader'},
            'credentials_readable_of_those': credential_files(),
            'accepted_credential_files': arguments.accept_credential_files, 'ledger': str(ledger.path),
            'ledger_before_usd': str(ledger.before), 'started': started, 'cap_usd': str(ledger.cap_usd),
            'total_cap_usd': str(ledger.total_cap_usd), 'limits': limits(plan, arms.skills, arms.other)}

    def written(sessions: list[Session], left: list[str]) -> None:
        endings, passed, passed_ran = tally(sessions)
        record = {**head, 'seconds': round(time.monotonic() - clock, 1), 'spent_usd': str(ledger.spent),
                  'ledger_usd': str(ledger.total), 'stopped': ledger.refused,
                  'ledger_changed': ledger.ledger_changed, 'endings': endings,
                  'passed_of_done': passed, 'passed_of_ended_by_the_arm': passed_ran,
                  'sessions': [{**vars(session), 'usd': str(session.usd)} for session in sessions], 'unfinished': left}
        partial = _partial(arguments.out)
        # (a file of its own, never through a link: a .partial linked to the ledger would empty it)
        try:
            _fresh(partial, (json.dumps(record, indent=1) + '\n').encode())
            os.replace(partial, arguments.out)
        except OSError as error:   # (the record lost, never the spend: the command stops, the ledger standing)
            ledger.stop(f'the out file could not be written ({type(error).__name__}): the command stops')

    sessions, left = run(plan, arms.skills, say, written)
    ledger.verify()
    head['tree_after'] = tree_state(REPOSITORY, skip=(*_written(arguments.out), arguments.ledger))
    written(sessions, left)
    _endings, passed, passed_ran = tally(sessions)
    say(f'{plan.arm}: passed {passed} of the done sessions and {passed_ran} of those ended by the arm '
        f'({len(sessions)} ran), '
        f'${ledger.spent:.2f} spent, ledger ${ledger.total:.2f} of ${ledger.total_cap_usd:.2f}'
        + (f'; stopped: {ledger.refused}' if ledger.refused else ''))
    return EXIT_STOPPED if ledger.refused else 0


if __name__ == '__main__':
    sys.exit(main())
