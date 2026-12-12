"""scripts/feature_gate.py: the roadmap gate's command line (docs/feature-tests/README.md).

  check [--strict-base]                   static, seconds, no test imported (a validate.sh step, `features`)
  seed                                    add a registry item for every CHANGELOG release that has none
  baseline --init | --shrink              write the allowed gaps once; drop the ones that closed
  stats [--section <slice file>]          items, proven, gaps, exemptions and checks elsewhere per kind
  register <item> <test> [--replace <old>]  the author registers a test (resolved, digested, not yet accepted); a
                                          parametrized pytest test by one case; --replace swaps out an entry of
                                          the session's own root, never accepted nor rejected (its author kept)
  brief <item> <test>                     what an evaluator gets: the item's CHANGELOG section, the test, the command
  accept|reject <item> <test> --verdict <file>        an evaluator records a verdict
  exempt <item> --layer L --kind K --reason R         propose an exemption
  review-exemption <item> --record <file>             another session reviews it
  live-verdict --item X --run R --sha S --time T --evidence P --reason R
                                          record the live check that closes a reviewed live-only exemption's e2e layer
  propose-gap --item X --approved T --reason R        the owner-approved gap that closes that e2e layer until the
                                          live verdict can be recorded; another session signs it (review-change --gap)
  run --sha <sha>                         every registered test on one build (a stub: report.py)

A session is ``--session <id>``, else ``$FEATURE_GATE_SESSION``. The base branch is ``$FEATURE_GATE_BASE_REF``
(default origin/voc-multiplayer). Every command that writes the registry holds its lock
(``.cache/feature-gate/registry.lock``). Exit codes: 0 ok; 1 the check found problems; 2 a command refused (it says
why); 3 the run stub.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import sys
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from . import carry, checks, gitio, items, ratchet, records, registry, report, resolve, support_change, verdict
from .checks import Ctx

ROOT = Path(__file__).resolve().parents[2]
LOCK = '.cache/feature-gate/registry.lock'


class Refused(Exception):
    """A command that will not do what it was asked (the message says why); exit 2."""


@contextlib.contextmanager
def registry_lock(root: Path) -> Iterator[None]:
    """One read-modify-write of the registry at a time, across every session of the tree (never through a link on
    ``.cache`` or ``.cache/feature-gate``)."""
    path = root / LOCK
    if (link := registry.link_on_path(path, root)) is not None:
        raise Refused(f'{link} is a link: the registry lock is never taken through one')
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _session(args: argparse.Namespace) -> str:
    value = getattr(args, 'session', None) or os.environ.get('FEATURE_GATE_SESSION', '')
    if not value:
        raise Refused('no session: pass --session or set FEATURE_GATE_SESSION')
    if not registry.is_session(value):
        raise Refused(f'{value!r} is not a session id (letters, digits, ".", "_", ":", "-", parts joined by "/")')
    return value


def _gate_files(root: Path) -> dict[str, str | None] | None:
    """The gate's own files as they are on disk (None: absent): the registry slices, the allowed list, package.json.
    gitio.read_base compares them with HEAD's to tell a change on top of HEAD from HEAD itself. None in CI, which
    checks out a commit, so nothing is ever on top there: a false difference (an encoding, a checkout filter) must
    never turn a CI check into HEAD compared with itself, which would let every change through."""
    if os.environ.get('GITHUB_ACTIONS'):
        return None
    paths = [sl.file for sl in registry.SLICES] + [ratchet.ALLOWED, 'package.json']
    return {p: (root / p).read_text(encoding='utf-8') if (root / p).is_file() else None for p in paths}


def _read_base(ctx: Ctx) -> gitio.Base:
    return gitio.read_base(ctx.git, ctx.base_ref, worktree=_gate_files(ctx.root))


def _strict(args: argparse.Namespace) -> bool:
    return bool(getattr(args, 'strict_base', False) or os.environ.get('GITHUB_ACTIONS'))


def _base(ctx: Ctx, args: argparse.Namespace, problems: list[str]) -> gitio.Base:
    given = getattr(args, 'base', None)
    if given:
        if not registry.is_sha(given):
            raise Refused(f'--base takes a commit sha (e.g. a last green one), not {given!r}')
        ctx.base_ref = given
    if ctx.base_ref == gitio.ZERO:
        if os.environ.get('GITHUB_ACTIONS') and os.environ.get('GITHUB_EVENT_NAME') == 'push':
            ctx.say('no base commit (the first push of a new branch): nothing to compare against')
        elif _strict(args):
            problems.append('the base ref is all zeros outside a push: no base to compare against (pass the base '
                            "branch's commit)")
        else:
            ctx.say('WARNING: the base ref is all zeros outside a push: nothing to compare against')
        return gitio.Base(ctx.base_ref, exists=True)
    base = _read_base(ctx)
    if base.note:
        ctx.say(base.note)
    if base.no_parent:
        lonely = f'the base ref {ctx.base_ref} is HEAD and HEAD has no parent here (a shallow clone?)'
        if _strict(args):
            problems.append(f'{lonely}: fetch the history (fetch-depth: 0) so the ratchet has a base to compare')
        else:
            ctx.say(f'WARNING: {lonely}: nothing to compare against (--strict-base makes this fail)')
    if not base.exists:
        if _strict(args):
            problems.append(f'the base ref {ctx.base_ref} does not exist (--strict-base or CI): fetch it '
                            '(git fetch origin) so the ratchet can compare against the base branch')
        else:
            ctx.say(f'WARNING: the base ref {ctx.base_ref} does not exist here: the ratchet ran without the base '
                    "branch's registry and allowed gaps (git fetch origin; --strict-base makes this fail)")
    problems += base.problems
    return base


def _allowed(ctx: Ctx) -> ratchet.Gaps | None:
    try:
        return ratchet.load_allowed(ctx.root)
    except ValueError as err:
        raise Refused(str(err)) from err


# ---- commands ----

def cmd_check(ctx: Ctx, args: argparse.Namespace) -> int:
    problems: list[str] = []
    base = _base(ctx, args, problems)
    ev = checks.evaluate(ctx, base)
    problems += ev.problems
    allowed = _allowed(ctx)
    if allowed is None:
        problems.append(f'no {ratchet.ALLOWED}: run `python3 scripts/feature_gate.py baseline --init` once')
    gaps = ev.gaps()
    problems += [f'{item_id}: an item after the gate ({registry.GATE}) never holds an allowed gap ({", ".join(layers)}): '
                 'it lands with its tests accepted'
                 for item_id, layers in sorted((allowed or {}).items())
                 if layers and registry.after_gate(registry.item_version(item_id))]
    base_gaps = ratchet.expand(base.allowed, ev.refined) if base.allowed is not None else None
    problems += ratchet.compare(gaps, ratchet.expand(allowed or {}, ev.refined), base_gaps)
    for p in problems:
        ctx.say(p)
    summary = (f'{len(ev.registry.items)} items, {ev.tests} tests registered ({len(ev.accepted)} accepted), '
               f'{ratchet.count(gaps)} gaps')
    if ev.carried:   # only when there is one, so the line reads as it always did
        summary += f', {len(ev.carried)} accepted carried (not replayed)'
    ctx.say(f'feature_gate check: {summary}: {"FAILED, " + str(len(problems)) + " problem(s)" if problems else "ok"}')
    return 1 if problems else 0


def cmd_seed(ctx: Ctx, _args: argparse.Namespace) -> int:
    with registry_lock(ctx.root):
        reg = registry.load(ctx.root)
        added = items.seed(reg, items.line_releases(checks.changelog(ctx.root)))
        registry.save(ctx.root, reg)
    for it in added:
        ctx.say(f'  {it["id"]} {it["kind"]}{" (uncertain: " + it["uncertain"] + ")" if it.get("uncertain") else ""}')
    ctx.say(f'seeded {len(added)} item(s)')
    return 0


def cmd_baseline(ctx: Ctx, args: argparse.Namespace) -> int:
    with registry_lock(ctx.root):
        allowed = _allowed(ctx)
        ev = checks.evaluate(ctx, _base(ctx, args, []))
        gaps = ev.gaps()
        if args.init:
            if allowed is not None:
                raise Refused(f'{ratchet.ALLOWED} already exists: the baseline is written once (use --shrink)')
            ratchet.save_allowed(ctx.root, gaps)
            ctx.say(f'allowed gaps: {ratchet.count(gaps)}')
            return 0
        if allowed is None:
            raise Refused(f'no {ratchet.ALLOWED} to shrink (baseline --init first)')
        kept = ratchet.shrink(ratchet.expand(allowed, ev.refined), gaps)
        ratchet.save_allowed(ctx.root, kept)
    ctx.say(f'allowed gaps: {ratchet.count(kept)} (was {ratchet.count(allowed)})')
    return 0


def cmd_stats(ctx: Ctx, args: argparse.Namespace) -> int:
    ev = checks.evaluate(ctx, _base(ctx, args, []))
    chosen = ev.registry.items
    if args.section:
        try:
            chosen = ev.registry.in_slice(registry.slice_by_file(args.section))
        except ValueError as err:
            raise Refused(str(err)) from err
    for line in report.stats_lines(chosen, ev.gaps(), ev.exempted, ev.live, ev.owner_gap):
        ctx.say(line)
    return 0


def _find(reg: registry.Registry, item_id: str, test: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    item = reg.by_id.get(item_id)
    if item is None:
        raise Refused(f'no registry item {item_id}')
    entry = next((e for layer in ('unit', 'e2e') for e in item.get(layer, []) if checks.tid_of(e) == test), None)
    return item, entry


def _replaceable(reg: registry.Registry, item_id: str, test: str, session: str) -> dict[str, Any]:
    """The entry ``register --replace`` may take out: registered by the session's own root, never accepted, never
    rejected."""
    _item, entry = _find(reg, item_id, test)
    if entry is None:
        raise Refused(f'{test} is not registered for {item_id}: nothing to replace')
    if not registry.is_session(entry.get('written_by')):
        raise Refused(f'{test} names no author (written_by {entry.get("written_by")!r} is not a session id): it is '
                      'never replaced')
    author = str(entry['written_by'])
    if registry.session_root(author) != registry.session_root(session):
        raise Refused(f'{test} is {author}\'s test: only a session of {registry.session_root(author)} replaces it '
                      f'(not {session})')
    if entry.get('accepted_by') or entry.get('accepted_at') or entry.get('verdict'):
        raise Refused(f'{test} is accepted for {item_id} (by {entry.get("accepted_by")} at {entry.get("accepted_at")}): '
                      'an accepted test is never replaced')
    if entry.get('rejections') or entry.get('needs_rewrite'):
        raise Refused(f'{test} was rejected {len(entry.get("rejections") or [])} time(s) for {item_id}: a rejected test '
                      f'leaves only through a reviewed `retire {test}` record (propose-change --retire, then '
                      'review-change --retire)')
    return entry


def _same_test(root: Path, item: dict[str, Any], fields: dict[str, Any], old: dict[str, Any] | None) -> None:
    """``check``'s rule, up front: one entry per test function in an item (a pytest node's cases are one test, and
    so are a vitest ``.each`` template's)."""
    key = resolve.test_key(fields, root)
    other = next((checks.tid_of(e) for layer in ('unit', 'e2e') for e in item.get(layer, [])
                  if e is not old and checks.tid_of(e) and resolve.test_key(e, root) == key), None)
    if other is not None:
        raise Refused(f'{resolve.test_id(fields)}: names the same test as {other} (one entry per test function in an '
                      f'item: swap the case with --replace {other})')


def _replace(item: dict[str, Any], old: dict[str, Any], entry: dict[str, Any], session: str) -> None:
    """``register --replace``: the new entry takes the old one's place in its layer (the end of its own layer when the
    runner's layer differs), and the old entry's author: the test is still theirs, so its evaluator may not be them.
    Who replaced it (``replaced_by``, the session) and what (``replaces``, the old test's id) are recorded beside."""
    entry['written_by'] = old['written_by']
    entry['replaced_by'] = session
    entry['replaces'] = resolve.test_id(old)
    old_layer = item[resolve.layer_of(old)]
    place = next(k for k, e in enumerate(old_layer) if e is old)
    del old_layer[place]
    layer = item[resolve.layer_of(entry)]
    layer.insert(place if old_layer is layer else len(layer), entry)


def cmd_register(ctx: Ctx, args: argparse.Namespace) -> int:
    session = _session(args)
    if args.replace == args.test:
        raise Refused(f'--replace names {args.test} itself: a test is replaced by another one')
    with registry_lock(ctx.root):
        reg = registry.load(ctx.root)
        old = _replaceable(reg, args.item, args.replace, session) if args.replace else None
        item, existing = _find(reg, args.item, args.test)
        if existing is not None:
            raise Refused(f'{args.test} is already registered for {args.item}')
        try:
            fields: dict[str, Any] = resolve.entry_from_id(args.test)
        except ValueError as err:
            raise Refused(str(err)) from err
        if args.drives:
            fields[resolve.DRIVES_KEY] = list(dict.fromkeys(args.drives))
        _same_test(ctx.root, item, fields, old)
        found = resolve.resolve(ctx.root, fields)
        problems = found.problems or resolve.case_problems(ctx.root, fields)
        if problems:
            raise Refused('; '.join(problems))
        entry: dict[str, Any] = {**fields, 'written_by': session, 'accepted_by': None, 'accepted_at': None,
                                 'digest': found.digest, 'verdict': None, 'rejections': []}
        if old is None:
            item[resolve.layer_of(entry)].append(entry)
        else:
            _replace(item, old, entry, session)
        registry.save(ctx.root, reg)
    done = (f'replaced {args.replace} (unaccepted, never rejected) with {args.test}, written by {entry["written_by"]}, '
            f'as {session}' if old is not None else f'registered {args.test}')
    ctx.say(f'{done} for {args.item} ({resolve.layer_of(entry)}); it counts once an evaluator accepts it')
    return 0


def _registered(reg: registry.Registry, item_id: str, test: str) -> tuple[dict[str, Any], dict[str, Any]]:
    item, entry = _find(reg, item_id, test)
    if entry is None:
        raise Refused(f'{test} is not registered for {item_id} (the author runs `register` first)')
    return item, entry


def cmd_brief(ctx: Ctx, args: argparse.Namespace) -> int:
    item, entry = _registered(registry.load(ctx.root), args.item, args.test)
    version = registry.item_version(str(item['id']))
    try:
        section = items.section(checks.changelog(ctx.root), version or '')
    except KeyError:
        section = f'(no CHANGELOG section for {item["id"]}: a planned item; read its design doc)'
    ctx.out.write(report.brief_text(item, entry, section, resolve.resolve(ctx.root, entry)))
    return 0


def _decide(ctx: Ctx, args: argparse.Namespace, outcome: str) -> tuple[registry.Registry, dict[str, Any], verdict.Verdict]:
    session = _session(args)
    reg = registry.load(ctx.root)
    _item, entry = _registered(reg, args.item, args.test)
    problems = checks.verdict_problems(ctx, args.item, entry, args.verdict, session, outcome)
    if problems:
        raise Refused('\n  '.join(['the verdict does not hold:', *problems]))
    v, error = checks.read_verdict(ctx, args.verdict)
    if v is None:
        raise Refused(str(error))
    return reg, entry, v


def cmd_accept(ctx: Ctx, args: argparse.Namespace) -> int:
    with registry_lock(ctx.root):
        # what register and a carry refuse (7.572.00): an entry that is not one case has nothing to judge
        if cases := resolve.case_problems(ctx.root, _registered(registry.load(ctx.root), args.item, args.test)[1]):
            raise Refused(f'{args.test} is not one case: ' + '; '.join(cases))
        reg, entry, v = _decide(ctx, args, 'ACCEPT')
        digest = resolve.resolve(ctx.root, entry).digest
        if len(entry['rejections']) >= 2 and (why := checks.rewrite_problems(ctx, args.item, entry)):
            rel = verdict.record_path(args.item, records.rewrite_name(args.test))
            raise Refused(f'{args.test} needs a rewrite: a reviewed `rewrite {args.test}` record ({rel}) clears it '
                          '(propose-change --rewrite, then another session review-change --rewrite): ' + '; '.join(why))
        entry.update(accepted_by=v.front['evaluator'], accepted_at=v.front['sha'],
                     verdict=os.path.normpath(args.verdict), digest=digest)
        entry.pop('needs_rewrite', None)
        entry.pop(carry.CARRIED_KEY, None)   # a replay's own verdict: whatever was carried before is behind it
        # What was judged, as this tree holds it (the evaluator's): later carries compare with it (voc-eval's 15:42).
        judged, why = carry.judged_now(ctx.git, ctx.root, _registered(reg, args.item, args.test)[0], entry, v,
                                       resolve.resolve(ctx.root, entry))
        entry.pop(carry.JUDGED_KEY, None)
        if judged is not None:
            entry[carry.JUDGED_KEY] = judged
        registry.save(ctx.root, reg)
    ctx.say(f'accepted {args.test} for {args.item} by {v.front["evaluator"]} at {v.front["sha"]}')
    if why:
        ctx.say('nothing recorded as judged, so a carry takes the fallback: ' + '; '.join(why))
    return 0


def _accepted_entries(reg: registry.Registry) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    return [(item, entry) for item in reg.items for layer in ('unit', 'e2e') for entry in item.get(layer, [])
            if entry.get('accepted_by') and isinstance(entry.get('verdict'), str)]


def _carry_audit(ctx: Ctx, accepted: list[tuple[dict[str, Any], dict[str, Any]]], seed: str) -> int:
    carried = [(f'{item["id"]}: {resolve.test_id(e)}', e[carry.CARRIED_KEY]) for item, e in accepted
               if isinstance(e.get(carry.CARRIED_KEY), dict) and carry.REVERTED_KEY not in e[carry.CARRIED_KEY]]
    trains = {tid: rec.get('to') for tid, rec in carried}
    for tid in carry.audit_picks(carried, seed, ctx.now):
        ctx.say(f'replay {tid} (carried by {trains[tid]}: a pick not red at its own assertion is --revert {trains[tid]})')
    ctx.say(f'feature_gate carry --audit (seed {seed}): {len(carried)} carried; replay the picks above on their breaks')
    return 0


def _carry_revert(ctx: Ctx, reg: registry.Registry, accepted: list[tuple[dict[str, Any], dict[str, Any]]],
                  ref: str) -> int:
    """Mark the carries made at ``ref`` reverted. The carry is kept, marked: the tool never carries it again, and check
    holds it moved, until an evaluator replays it (accept drops the record). Exit 1 when none was made there."""
    # A full sha is taken as written: the train that made the carries may be gone from this clone, its `to` not.
    sha = ref if registry.is_sha(ref) and len(ref) == 40 else gitio.commit_of(ctx.git, ref)
    if sha is None:
        raise Refused(f'--revert {ref}: no such commit here (give the full 40-character sha of the carrying train)')
    dropped = [e for _, e in accepted if isinstance(e.get(carry.CARRIED_KEY), dict)
               and sha in (e[carry.CARRIED_KEY].get('trains') or [e[carry.CARRIED_KEY].get('to')])]
    for entry in dropped:
        entry[carry.CARRIED_KEY][carry.REVERTED_KEY] = sha
        ctx.say(f'moved again, for an evaluator: {resolve.test_id(entry)}')
    if dropped:
        registry.save(ctx.root, reg)
    # Every record a reverted entry names, even one a later train's carry used: voiding sends entries back to an
    # evaluator and never accepts one, so voiding too much is the safe side (voc-eval's condition 4).
    _void_support(ctx, {str(e[carry.CARRIED_KEY][support_change.CARRIED_SUPPORT_KEY]) for e in dropped
                        if e[carry.CARRIED_KEY].get(support_change.CARRIED_SUPPORT_KEY)}, sha)
    ctx.say(f'feature_gate carry --revert {sha}: {len(dropped)} carry(ies) reverted')
    return 0 if dropped else 1


def _carry_one(ctx: Ctx, item: dict[str, Any], entry: dict[str, Any], head: str) -> str | None:
    """One accepted entry: 'carried' (its record written now), 'moved' (named, for an evaluator), or None (not moved,
    or carried before and still carrying: its record, and its ``to``, the train that made it, stay as they are)."""
    tid = f'{item["id"]}: {resolve.test_id(entry)}'
    found = resolve.resolve(ctx.root, entry)
    v, error = checks.read_verdict(ctx, str(entry['verdict']))
    if v is None:
        ctx.say(f'{tid}: moved, for an evaluator: {error}')
        return 'moved'
    rec = entry.get(carry.CARRIED_KEY)
    if isinstance(rec, dict) and carry.REVERTED_KEY in rec:
        ctx.say(f'{tid}: moved, for an evaluator: its carry was reverted at {rec[carry.REVERTED_KEY]}')
        return 'moved'
    if not isinstance(rec, dict) and v.front.get('digest') == found.digest and gitio.descends(
            ctx.git, str(v.front.get('sha')), 'HEAD'):
        return None
    decision, _ = checks.carry_decision(ctx, item, entry, found)
    if not decision.carries:
        ctx.say(f'{tid}: moved, for an evaluator: ' + '; '.join(decision.reasons))
        return 'moved'
    if isinstance(rec, dict) and entry.get('digest') == found.digest:
        return None
    ctx.say(f'{tid}: carried from {v.front.get("sha")}')
    entry['digest'] = found.digest
    entry[carry.CARRIED_KEY] = carry.record(rec, str(v.front.get('sha')), head, decision, ctx.now)
    return 'carried'


def cmd_carry(ctx: Ctx, args: argparse.Namespace) -> int:
    """Carry each moved acceptance whose evidence still holds (carry.py), list the rest; ``--write`` saves the carried
    records, ``--audit`` names the carried entries this train replays, ``--revert <sha>`` marks the carries made at
    that sha reverted (an audit's pick not red at its own assertion), so their entries stay moved, for an evaluator."""
    head = gitio.commit_of(ctx.git, 'HEAD', ours=True)
    if head is None:
        raise Refused('HEAD is no commit here')
    if bool(args.seed) != bool(args.audit):
        raise Refused('--audit takes --seed <nonce>, the evaluator\'s (whoever builds the train must not choose the '
                      'pick), and --seed is only the audit\'s')
    with registry_lock(ctx.root):
        reg = registry.load(ctx.root)
        accepted = _accepted_entries(reg)
        if args.audit:
            return _carry_audit(ctx, accepted, args.seed)
        if args.revert:
            return _carry_revert(ctx, reg, accepted, args.revert)
        outcomes = [_carry_one(ctx, item, entry, head) for item, entry in accepted]
        done, refused = outcomes.count('carried'), outcomes.count('moved')
        if args.write and done:
            registry.save(ctx.root, reg)
    ctx.say(f'feature_gate carry: {done} carried, {refused} moved for an evaluator'
            + ('' if args.write else ' (dry run: --write saves the carries)'))
    return 0


def _support_record(ctx: Ctx, rec_id: str) -> tuple[Path, dict[str, Any]]:
    path = ctx.root / support_change.record_path(rec_id)
    if not path.is_file():
        raise Refused(f'no support-change record {rec_id} ({support_change.record_path(rec_id)})')
    try:
        rec = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as err:
        raise Refused(f'{support_change.record_path(rec_id)} cannot be read ({err})') from err
    if not isinstance(rec, dict):
        raise Refused(f'{support_change.record_path(rec_id)} is not a record (an object)')
    return path, rec


def _write_support(path: Path, rec: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def _void_support(ctx: Ctx, used: set[str], sha: str) -> None:
    """Void each support-change record a reverted carry used (after the revert is saved, so a record that cannot
    be read stops nothing: it is named, and its carries are reverted all the same)."""
    for rec_id in sorted(used):
        try:
            path, rec = _support_record(ctx, rec_id)
        except (Refused, ValueError) as err:
            ctx.say(f'the support-change record {rec_id} could not be voided ({err}): void it by hand')
            continue
        if rec.get('voided_at') is None:
            _write_support(path, {**rec, 'voided_at': sha})
            ctx.say(f'voided the support-change record {rec_id}: it carries nothing again')


def _support_problems(ctx: Ctx, rec: dict[str, Any]) -> list[str]:
    return support_change.problems_of(rec, lambda sha, rel: gitio.show(ctx.git, sha, rel),
                                      lambda sha: gitio.commit_of(ctx.git, f'{sha}^', ours=True))


def cmd_support_change(ctx: Ctx, args: argparse.Namespace) -> int:
    """Propose a support-change record (support_change.py: one autouse fixture added to, or extended in, a conftest
    by the train's commit), or review another session's. The machine check runs on both; a review records the
    reviewer and the commit reviewed on."""
    session = _session(args)
    if args.action == 'propose':
        return _propose_support(ctx, args, session)
    return _review_support(ctx, args, session)


def _propose_support(ctx: Ctx, args: argparse.Namespace, session: str) -> int:
    path = ctx.root / support_change.record_path(args.id)
    if path.exists():
        raise Refused(f'{support_change.record_path(args.id)} exists: a record is written once')
    if not args.train:
        raise Refused('propose takes --train <the commit that made the change>')
    train = gitio.commit_of(ctx.git, args.train)
    parent = gitio.commit_of(ctx.git, f'{args.train}^', ours=True) if train else None
    if train is None or parent is None:
        raise Refused(f'--train {args.train}: no commit with a parent here')
    files = []
    for spec in args.file or []:
        rel, sep, name = spec.partition(':')
        if not sep or not name:
            raise Refused(f'--file {spec!r} is not PATH:FIXTURE')
        before, after = gitio.show(ctx.git, parent, rel), gitio.show(ctx.git, train, rel)
        files.append({'path': rel, 'before': support_change.sha256(before or ''),
                      'after': support_change.sha256(after or ''), 'fixture': name})
    rec = {'id': args.id, 'train': train, 'files': files, 'reason': args.reason or '', 'proposed_by': session,
           'reviewed_by': None, 'reviewed_at': None, 'voided_at': None}
    voided = support_change.voided_changes(support_change.load(ctx.root)[0])
    if any((f['path'], f['before'], f['after']) in voided for f in files):
        raise Refused('a voided record named this change: it never carries again (an evaluator replays its '
                      'entries)')
    problems = support_change.shape_problems(rec) + [
        p for p in _support_problems(ctx, rec) if p != 'not reviewed yet']
    if problems:
        raise Refused('; '.join(problems))
    _write_support(path, rec)
    ctx.say(f'proposed the support-change record {args.id} ({support_change.record_path(args.id)}): it carries once '
            'another session reviews it (support-change review)')
    return 0


def _review_support(ctx: Ctx, args: argparse.Namespace, session: str) -> int:
    path, rec = _support_record(ctx, args.id)
    if rec.get('reviewed_by') is not None:
        raise Refused(f"{args.id} was reviewed by {rec['reviewed_by']} at {rec['reviewed_at']}")
    sha = gitio.commit_of(ctx.git, args.sha or '')
    if sha is None:
        raise Refused('--sha: the commit you reviewed it on, here')
    if not gitio.descends(ctx.git, str(rec.get('train')), sha):
        raise Refused(f"--sha {sha} does not hold the record's train {rec.get('train')}: review it on a commit "
                      'that has the change')
    rec = {**rec, 'reviewed_by': session, 'reviewed_at': sha}
    problems = support_change.shape_problems(rec) + _support_problems(ctx, rec)
    if problems:
        raise Refused('; '.join(problems))
    _write_support(path, rec)
    ctx.say(f'reviewed the support-change record {args.id} at {sha}')
    return 0


def _escalate(ctx: Ctx, line: str) -> None:
    ctx.say(line)
    ledger = os.environ.get('FEATURE_GATE_ESCALATIONS')
    if not ledger:
        return
    try:
        fd = os.open(ledger, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    except OSError as err:
        ctx.say(f'feature_gate: cannot append to {ledger} ({err.strerror}): the escalate line is above')
        return
    with os.fdopen(fd, 'a', encoding='utf-8') as fh:
        fh.write(line + '\n')


def cmd_reject(ctx: Ctx, args: argparse.Namespace) -> int:
    with registry_lock(ctx.root):
        reg, entry, v = _decide(ctx, args, 'REJECT')
        entry['rejections'].append({'by': v.front['evaluator'], 'at': v.front['sha'],
                                    'digest': resolve.resolve(ctx.root, entry).digest, 'reasons': v.sections['Reasons']})
        entry.update(accepted_by=None, accepted_at=None, verdict=None)
        entry.pop(carry.CARRIED_KEY, None)   # no acceptance left to carry, nor anything judged for one
        entry.pop(carry.JUDGED_KEY, None)
        rewrite = len(entry['rejections']) >= 2
        if rewrite:
            entry['needs_rewrite'] = True
        registry.save(ctx.root, reg)
    ctx.say(f'rejected {args.test} for {args.item} ({len(entry["rejections"])} rejection(s)); its author fixes it')
    if rewrite:
        _escalate(ctx, f'escalate: {args.test}: rejected twice for {args.item}; a rewrite session makes the code testable')
    return 0


def _item(reg: registry.Registry, item_id: str) -> dict[str, Any]:
    item = reg.by_id.get(item_id)
    if item is None:
        raise Refused(f'no registry item {item_id}')
    return item


def cmd_exempt(ctx: Ctx, args: argparse.Namespace) -> int:
    session = _session(args)
    with registry_lock(ctx.root):
        reg = registry.load(ctx.root)
        item = _item(reg, args.item)
        ex = {'layer': args.layer, 'kind': args.kind, 'reason': args.reason, 'proposed_by': session,
              'reviewed_by': None, 'reviewed_at': None}
        problems = registry.exemption_problems(ex, item.get('kind'))
        if problems:
            raise Refused('; '.join(problems))
        item['exemption'] = ex
        registry.save(ctx.root, reg)
    ctx.say(f'proposed the exemption {records.exemption_change(ex)} for {args.item}; it counts once another session '
            f'reviews it ({verdict.record_path(args.item, records.EXEMPTION)}, review-exemption)')
    return 0


def cmd_review_exemption(ctx: Ctx, args: argparse.Namespace) -> int:
    session = _session(args)
    with registry_lock(ctx.root):
        reg = registry.load(ctx.root)
        ex = _item(reg, args.item).get('exemption')
        if not isinstance(ex, dict):
            raise Refused(f'{args.item} has no exemption to review (exempt first)')
        expected = verdict.record_path(args.item, records.EXEMPTION)
        if os.path.normpath(args.record) != expected:
            raise Refused(f'the record must be {expected}, not {args.record}')
        problems, front = records.problems(ctx.root, expected, item_id=args.item, change=records.exemption_change(ex),
                                           proposer=ex['proposed_by'], reviewer=session)
        if not problems:
            base = _read_base(ctx)
            ex_reviewed = dict(ex, reviewed_by=session)
            problems = checks.exemption_problems(ctx, args.item, ex_reviewed, front['sha'], base.fork)
        if problems:
            raise Refused('\n  '.join(['the record does not hold:', *problems]))
        ex.update(reviewed_by=session, reviewed_at=front['sha'])
        registry.save(ctx.root, reg)
    ctx.say(f'reviewed the exemption {records.exemption_change(ex)} for {args.item} ({session} at {front["sha"]})')
    return 0


def _plain(args: argparse.Namespace, names: tuple[str, ...]) -> None:
    """A record line takes one plain line: no newline or control character in any of these arguments."""
    for name in names:
        value = getattr(args, name, None) or ''
        if any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise Refused(f'--{name} holds a newline or a control character: a record line takes one plain line')


def _exemption_reviewed(ctx: Ctx, item: dict[str, Any]) -> tuple[list[str], bool]:
    """The item's exemption's problems and whether its review holds, against the base branch (check's own rule:
    checks.exemption_review); the one place a command reads the base for it."""
    base = _read_base(ctx)
    base_item = base.registry.by_id.get(str(item['id'])) if base.registry else None
    return checks.exemption_review(ctx, item, base_item, base.fork if base.registry is not None else None)


def _reviewed_live_only(ctx: Ctx, item: dict[str, Any], closes: str) -> dict[str, Any]:
    """The item's live-only exemption of the e2e layer (or all), refused unless it is one and its review holds."""
    item_id = str(item['id'])
    ex = item.get('exemption')
    if not registry.live_exemption(ex):
        raise Refused(f'{item_id} has no live-only exemption of the e2e layer (or all): {closes} (exempt --kind '
                      'live-only, then another session review-exemption)')
    why, reviewed = _exemption_reviewed(ctx, item)
    if not reviewed:
        raise Refused('\n  '.join([(f"{item_id}'s live-only exemption is not reviewed, or its review does not "
                                    'hold: another session reviews it first (review-exemption)'), *why]))
    return ex


def cmd_live_verdict(ctx: Ctx, args: argparse.Namespace) -> int:
    """Records the live check (by convention the release's `b-` live run: its id, the deployed sha, its time and its
    evidence) that closes the e2e layer of the item's reviewed live-only exemption; refused without that review, or when the record would not
    hold (check's own rule, before anything is written: among others, the session shares no root with the exemption's
    proposer and the deployed sha holds the item's release)."""
    session = _session(args)
    if not registry.ID_RE.fullmatch(args.item):
        raise Refused(f'{args.item!r} is not an item id')
    _plain(args, ('run', 'sha', 'time', 'evidence', 'reason'))
    with registry_lock(ctx.root):
        item = _item(registry.load(ctx.root), args.item)
        ex = _reviewed_live_only(ctx, item, 'a live verdict closes only that')
        rel = verdict.record_path(args.item, records.LIVE_VERDICT)
        front = {'item': args.item, 'change': records.exemption_change(ex), 'run': args.run, 'sha': args.sha,
                 'time': args.time, 'evidence': args.evidence, 'result': records.LIVE_RESULT, 'recorded_by': session}
        problems = checks.live_verdict_problems(ctx, args.item, ex, front, args.reason)
        if problems:
            raise Refused('\n  '.join(['the live verdict does not hold:', *problems]))
        records.write_live(ctx.root, rel, front, args.reason)
    ctx.say(f'recorded the live verdict of run {args.run} on {args.sha} for {args.item} ({rel}): it closes the e2e '
            f'layer of {front["change"]}')
    return 0


def cmd_propose_gap(ctx: Ctx, args: argparse.Namespace) -> int:
    """Proposes the owner-approved gap (owner-gap.md) that closes the e2e layer of the item's reviewed live-only
    exemption until its live verdict can be recorded; refused without that review, once the live verdict holds, over
    a reviewed record, or when the record's own words would not hold. Another session signs it (review-change --gap)."""
    session = _session(args)
    if not registry.ID_RE.fullmatch(args.item):
        raise Refused(f'{args.item!r} is not an item id')
    _plain(args, ('approved', 'reason'))
    rel = verdict.record_path(args.item, records.OWNER_GAP)
    with registry_lock(ctx.root):
        item = _item(registry.load(ctx.root), args.item)
        ex = _reviewed_live_only(ctx, item, 'an owner gap closes only its e2e layer')
        existing = records.read(ctx.root, rel)
        if existing is not None and existing.front.get('reviewer'):
            raise Refused(f'{rel} is reviewed: to propose another, delete it first (git rm {rel}: removing an owner '
                          'gap takes no record) and propose again')
        if checks.live_verdict(ctx, item, True)[1]:
            raise Refused(f"{args.item}'s live verdict holds: its e2e layer is closed, so there is no gap to allow")
        front = {'item': args.item, 'change': records.exemption_change(ex), 'layer': records.GAP_LAYER,
                 'approved': args.approved, 'proposed_by': session}
        problems = records.gap_words(front, args.reason, rel) + checks.owner_gap_sessions(front, ex)
        problems += records.gap_time_problems(args.approved, ctx.now)
        if not args.reason.strip():
            problems.append(f'{rel}: Reasons: empty')
        if problems:
            raise Refused('\n  '.join(['the owner gap would not hold:', *problems]))
        records.write(ctx.root, rel, front, args.reason, records.GAP_FRONT)
    ctx.say(f'proposed the owner gap of {front["change"]} for {args.item} ({rel}); it holds once another session '
            f'reviews it (review-change {args.item} --gap), until its live verdict is recorded')
    return 0


def _decision_of(args: argparse.Namespace) -> tuple[str, str]:
    """(the session, the record) of a propose-change / review-change: the item's decision.md, with ``--retire`` the
    record that lets that rejected test leave the registry, with ``--rewrite`` the one that clears its rewrite bar, or
    with ``--gap`` (review-change only) the item's owner-gap.md."""
    session = _session(args)
    if not registry.ID_RE.fullmatch(args.item):
        raise Refused(f'{args.item!r} is not an item id')
    _plain(args, ('change', 'reason', 'tree', 'sha', 'retire', 'rewrite'))
    if [bool(getattr(args, name, None)) for name in ('retire', 'rewrite', 'gap')].count(True) > 1:
        raise Refused('a record is one of --retire, --rewrite or --gap')
    if getattr(args, 'retire', None):
        name = records.retire_name(args.retire)
    elif getattr(args, 'rewrite', None):
        name = records.rewrite_name(args.rewrite)
    elif getattr(args, 'gap', False):
        name = records.OWNER_GAP
    else:
        name = records.DECISION
    return session, verdict.record_path(args.item, name)


def cmd_propose_change(ctx: Ctx, args: argparse.Namespace) -> int:
    session, rel = _decision_of(args)
    existing = records.read(ctx.root, rel)
    if existing is not None and existing.front.get('reviewer'):
        raise Refused(f'{rel} is reviewed: remove it in its own reviewed change (git rm) before proposing another')
    if [bool(args.change), bool(args.retire), bool(args.rewrite)].count(True) != 1:
        raise Refused('give one of --change "<the words check prints>", --retire <test id> or --rewrite <test id>')
    args.change = args.change or (f'retire {args.retire}' if args.retire else f'rewrite {args.rewrite}')
    records.write(ctx.root, rel, {'item': args.item, 'change': args.change, 'proposed_by': session}, args.reason)
    ctx.say(f'proposed {args.change!r} for {args.item} ({rel}); it holds once another session reviews it (review-change)')
    return 0


def _signed_problems(ctx: Ctx, args: argparse.Namespace, rel: str, front: dict[str, str], session: str,
                     item: dict[str, Any] | None) -> list[str]:
    """Why a signed record does not hold: a decision, retire or rewrite record by its own words; an owner gap (its
    ``item`` given) by check's whole rule (the item's reviewed live-only exemption, the record's words, its sha)."""
    if item is not None:
        return checks.owner_gap_problems(ctx, item, _exemption_reviewed(ctx, item)[1], reviewer=session)
    problems, _ = records.problems(ctx.root, rel, item_id=args.item, change=front.get('change', ''), reviewer=session)
    return problems or gitio.sha_problems(ctx.git, args.sha)


def cmd_review_change(ctx: Ctx, args: argparse.Namespace) -> int:
    session, rel = _decision_of(args)
    gap = bool(getattr(args, 'gap', False))
    record = records.read(ctx.root, rel)
    if record is None:
        raise Refused(f'no owner gap {rel} to review (propose-gap first)' if gap
                      else f'no decision record {rel} to review (propose-change first)')
    item = _item(registry.load(ctx.root), args.item) if gap else None   # before signing: a refusal changes nothing
    front = dict(record.front) | {'reviewer': session, 'sha': args.sha, 'tree': args.tree}
    # The front matter only, with the record's own fields: every section below it stays as written.
    was = records.sign(ctx.root, rel, front, records.GAP_FRONT if gap else records.FRONT)
    problems = _signed_problems(ctx, args, rel, front, session, item)
    base = _read_base(ctx)
    if not problems and base.fork and not gitio.descends(ctx.git, base.fork, args.sha):
        problems = [f"the sha {args.sha} does not descend from the base branch's commit {base.fork}"]
    if problems:
        records.restore(ctx.root, rel, was)   # back exactly as it was
        raise Refused('\n  '.join(['the review does not hold:', *problems]))
    ctx.say(f'reviewed {front.get("change")!r} for {args.item} ({session} at {args.sha})')
    return 0


def cmd_run(ctx: Ctx, args: argparse.Namespace) -> int:
    for line in report.run_plan(registry.load(ctx.root).items, args.sha):
        ctx.say(line)
    return report.STUB_EXIT


def _add_carry_and_run(sub: Any) -> None:
    carried = sub.add_parser('carry', help='carry each moved acceptance whose evidence still holds, with no replay')
    mode = carried.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='save the carried records (else a dry run)')
    mode.add_argument('--audit', action='store_true', help='name the carried entries this train replays anyway')
    mode.add_argument('--revert', metavar='SHA', help='mark the carries made at this sha reverted: their entries stay moved until replayed')
    carried.add_argument('--seed', help="the audit's seed, a nonce the evaluator gives (required with --audit)")
    run = sub.add_parser('run', help='every registered test on one build (stub)')
    run.add_argument('--sha', required=True)


def _add_support_change(sub: Any) -> None:
    support = sub.add_parser('support-change', help='propose or review a support-change record (the carry past one '
                                                    'autouse fixture added to a conftest)')
    support.add_argument('action', choices=('propose', 'review'))
    support.add_argument('id', help='the record\'s id, a lower-case slug (its file is support-changes/<id>.json)')
    support.add_argument('--train', help='propose: the commit that made the change')
    support.add_argument('--file', action='append', metavar='PATH:FIXTURE',
                         help='propose: a conftest and the fixture the train added or extended; repeat for each')
    support.add_argument('--reason', help='propose: why the fixture changes no test\'s evidence')
    support.add_argument('--sha', help='review: the commit you reviewed it on')
    support.add_argument('--session')


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog='feature_gate.py', description='The roadmap gate (docs/feature-tests/README.md).')
    sub = p.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check', help='static check of the registry, the tests, the verdicts and the ratchet')
    check.add_argument('--strict-base', action='store_true', help='fail when the base ref does not exist (CI does)')
    sub.add_parser('seed', help='add an item for every CHANGELOG release that has none')
    base = sub.add_parser('baseline', help='write the allowed gaps (--init, once) or drop the closed ones (--shrink)')
    mode = base.add_mutually_exclusive_group(required=True)
    mode.add_argument('--init', action='store_true')
    mode.add_argument('--shrink', action='store_true')
    stats = sub.add_parser('stats', help='items, proven, gaps, exemptions and checks elsewhere per kind')
    stats.add_argument('--section', help='one slice file, e.g. docs/feature-tests/phase1-2.json')
    for cmd in (check, base, stats):
        cmd.add_argument('--base', help='compare against this commit instead of the base ref (e.g. a last green sha)')
    propose = sub.add_parser('propose-change', help='propose a change a reviewed decision record lets through')
    propose.add_argument('item')
    propose.add_argument('--change', help="the program's own words for it, as check prints them")
    propose.add_argument('--reason', required=True)
    propose.add_argument('--session')
    review = sub.add_parser('review-change', help="review another session's proposed change")
    review.add_argument('item')
    for cmd in (propose, review):
        cmd.add_argument('--retire', help='a rejected test id: the record that lets it leave the registry')
        cmd.add_argument('--rewrite', help='a test rejected twice: the record that clears its rewrite bar')
    review.add_argument('--gap', action='store_true', help="the item's owner-approved gap (owner-gap.md, propose-gap)")
    review.add_argument('--sha', required=True, help='the commit you reviewed it on (HEAD of the tree)')
    review.add_argument('--tree', required=True, help='git write-tree of the staged tree you saw (informational)')
    review.add_argument('--session')
    for name, text in (('register', 'the author registers a test'), ('brief', "an evaluator's brief"),
                       ('accept', 'record an ACCEPT'), ('reject', 'record a REJECT')):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument('item')
        cmd.add_argument('test')
        if name != 'brief':
            cmd.add_argument('--session', help='your session id (else $FEATURE_GATE_SESSION)')
        if name in ('accept', 'reject'):
            cmd.add_argument('--verdict', required=True)
        if name == 'register':
            cmd.add_argument('--replace', metavar='OLD_TEST',
                             help="a test of the item by the session's own root, never accepted nor rejected, that "
                                  'this one takes the place of (its author kept)')
            cmd.add_argument('--drives', metavar='PATH', action='append',
                             help='a repository file the test runs through a subprocess (a script, another test), '
                                  'in its digest; repeat for each')
    exempt = sub.add_parser('exempt', help='propose an exemption for an item')
    exempt.add_argument('item')
    exempt.add_argument('--layer', required=True, choices=registry.LAYERS)
    exempt.add_argument('--kind', required=True, choices=registry.EXEMPTION_KINDS)
    exempt.add_argument('--reason', required=True)
    exempt.add_argument('--session')
    rev = sub.add_parser('review-exemption', help="review another session's exemption")
    rev.add_argument('item')
    rev.add_argument('--record', required=True)
    rev.add_argument('--session')
    live = sub.add_parser('live-verdict', help="record the live check that closes a reviewed live-only exemption's e2e")
    live.add_argument('--item', required=True)
    live.add_argument('--run', required=True, help='the live run id')
    live.add_argument('--sha', required=True, help='the deployed commit (40 hex digits)')
    live.add_argument('--time', required=True, help='when it ran, YYYY-MM-DDTHH:MM:SSZ (UTC)')
    live.add_argument('--evidence', required=True, help="the run's output, a repository path git holds (tracked or staged)")
    live.add_argument('--reason', required=True)
    live.add_argument('--session')
    gap = sub.add_parser('propose-gap', help="propose the owner-approved gap that closes a reviewed live-only "
                                             "exemption's e2e layer until its live verdict is recorded")
    gap.add_argument('--item', required=True)
    gap.add_argument('--approved', required=True, help='when the owner approved it, YYYY-MM-DDTHH:MM:SSZ (UTC)')
    gap.add_argument('--reason', required=True,
                     help="the owner's approval, quoted, and what the pre-landing live check showed")
    gap.add_argument('--session')
    _add_support_change(sub)
    _add_carry_and_run(sub)
    return p


COMMANDS = {'check': cmd_check, 'seed': cmd_seed, 'baseline': cmd_baseline, 'stats': cmd_stats,
            'register': cmd_register, 'brief': cmd_brief, 'accept': cmd_accept, 'reject': cmd_reject,
            'exempt': cmd_exempt, 'review-exemption': cmd_review_exemption, 'support-change': cmd_support_change, 'live-verdict': cmd_live_verdict,
            'propose-gap': cmd_propose_gap,
            'propose-change': cmd_propose_change, 'review-change': cmd_review_change, 'carry': cmd_carry,
            'run': cmd_run}


def main(argv: list[str], root: Path | None = None, git: gitio.Git | None = None, now: datetime | None = None) -> int:
    tree = root or ROOT
    args = _parser().parse_args(argv)
    ctx = Ctx(tree, git or gitio.run_git(tree), sys.stdout, sys.stderr)
    if now is not None:   # an injected clock (tests); else Ctx's own, the current UTC time
        ctx.now = now
    try:
        ctx.base_ref = gitio.check_ref(os.environ.get('FEATURE_GATE_BASE_REF') or gitio.DEFAULT_BASE)
        return COMMANDS[args.command](ctx, args)
    except (Refused, ValueError) as err:
        ctx.err.write(f'feature_gate {args.command}: {err}\n')
        return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
