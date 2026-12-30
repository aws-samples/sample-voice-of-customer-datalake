"""The two lists of docs/multi-workspace.md "The retention windows' platform home" (7.133.00, projects 3h-M0c), pinned.

The spec names every reader and writer of a source's retention window, each switched to the platform row
(shared/retention_defaults.py), and every caller that reads no window (a source's ids, names, PII policy,
restriction or Radar brand). This test greps ``lambda/``, ``plugins/``, ``scripts/`` and ``frontend/src/`` for the
names the spec greps for (tests left out) and fails on a file in neither list, or a listed file that no longer
matches: a new window reader cannot be missed. The old merge is gone, and every switched Python reader names the one
symbol through which it reaches the platform row (``REACHES``).
"""
from __future__ import annotations

import re
from pathlib import Path

from shared.test.repo_paths import repo_root

_APP = repo_root()
#: The spec's grep, plus the platform row's own readers (7.133.00).
_NAMES = re.compile(
    r'archive_mode|prepare_messages|load_source_profiles|load_source_settings|cached_source_profile|SETTINGS#sources|SOURCES_SETTINGS_KEY'
    r'|retention_days|retention_legal_basis|_DEPLOYMENT_WINDOW|retention_cutoffs|keepForever|retentionText'
    r'|DEFAULT_RETENTION_DAYS|with_platform_window|load_windows|cached_windows_or_none|read_windows')
_ROOTS = ('lambda', 'plugins', 'scripts', 'frontend/src')
_SUFFIXES = ('.py', '.ts', '.tsx')

#: Readers and writers of a window, each switched to the platform row (the spec's first list, and the row's home).
SWITCHED = frozenset({
    'lambda/shared/source_profiles.py',          # cached_source_profile_strict: with_platform_window
    'lambda/shared/source_policy.py',            # archive_mode reads the window its caller's profile carries
    'lambda/shared/raw_copy.py',                 # source_archive_mode, through cached_source_profile_strict
    'plugins/_shared/raw_original.py',           # through raw_copy
    'lambda/shared/ingest_archive.py',           # upload_profile: with_platform_window
    'lambda/api/manual_import_handler.py',       # upload_profile, then prepare_messages
    'lambda/api/feedback_form_handler.py',       # the form import: cached_source_profile_strict, prepare_messages
    'lambda/jobs/retention/handler.py',          # _retention_setup: the cutoffs and legal bases
    'lambda/jobs/retention/form_tests.py',       # the run's cutoffs
    'lambda/shared/retention.py',                # retention_cutoffs
    'lambda/api/settings_handler.py',            # GET/PUT /settings/sources: no window in a profile
    'lambda/shared/retention_defaults.py',       # the platform row
    'lambda/shared/retention_windows_routes.py',  # GET/PUT /settings/retention-windows
    'scripts/retention/move_windows.py',         # the upgrade step
    'lambda/custom_resources/retention_defaults_born.py',  # a born deployment's empty row (3h-S12a)
    'frontend/src/api/sourceProfilesApi.ts',
    'frontend/src/components/SourcesManager/SourcesManager.tsx',
    'frontend/src/components/SourcesManager/SourceProfileEditor.tsx',
    'frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx',  # once moved: the windows' own Save (7.570.00)
    'frontend/src/components/SourcesManager/sourceDraft.ts',
    'frontend/src/components/SourcesManager/piiPolicy.ts',
})
#: Callers that read no window (the spec's second list), and the modules that only name the field.
NO_WINDOW = frozenset({
    'lambda/api/users_handler.py',               # the users API's source access
    'lambda/api/radar_handler.py',
    'lambda/jobs/radar_scan/handler.py',
    'lambda/briefing/radar_cards.py',
    'lambda/shared/prompt_labels_store.py',
    'lambda/processor/handler.py',               # its four: the profile, the PII fallback, _sources_failed, Radar
    'lambda/shared/category_gate.py',            # read_restricted_sources
    'lambda/api/data_explorer_handler.py',       # PII policy only
    'lambda/shared/feedback_field_edits.py',     # PII policy only
    'lambda/jobs/category_reprocess/pii_replay.py',  # PII policy only (8.00.00, G135: a raw replay's)
    'plugins/_shared/source_policy_gate.py',     # PII policy only
    'lambda/shared/legal_basis.py',              # names the field in its docstring
    'lambda/shared/radar_brands.py',             # names the field in its docstring
    'lambda/conftest.py',                        # the tests' cache reset
    'lambda/custom_resources/source_policy_default.py',  # a new deployment's profiles row: no profile, no window
    'scripts/workspaces/migrate_copy.py',        # the migration's settings copy: leaves each profile's window out
    'lambda/jobs/retention/silver_redaction.py',  # the Silver pass (M3b): a source's pii_llm only (PII policy only)
    'lambda/jobs/retention/file_rewrite.py',     # names archive_mode in its docstring (a window keeps no whole file)
    'lambda/shared/catalogue_settings.py',       # the data catalogue (G140): names the row and a profile's old field
})
#: The one symbol each switched Python reader must use to reach the platform row (or the merged reader it goes
#: through), so a reader taken back to a profile's window fails here, not only in its behaviour tests.
REACHES = {
    'lambda/shared/source_profiles.py': 'with_platform_window',
    'lambda/shared/ingest_archive.py': 'with_platform_window',
    'lambda/shared/raw_copy.py': 'cached_source_profile_strict',
    'plugins/_shared/raw_original.py': 'source_archive_mode',
    'lambda/api/manual_import_handler.py': 'upload_profile',
    'lambda/api/feedback_form_handler.py': 'cached_source_profile_strict',
    'lambda/jobs/retention/handler.py': 'load_windows',
    'lambda/jobs/retention/form_tests.py': "run.get('cutoffs')",
    'lambda/api/settings_handler.py': 'carried_windows',
    'lambda/shared/retention_windows_routes.py': 'read_windows',
    'scripts/retention/move_windows.py': 'stored_windows',
    'lambda/custom_resources/retention_defaults_born.py': "'PLATFORM#retention'",  # inline: the row's key
}
#: The switched files that define a reader rather than reach the row (``archive_mode``, ``retention_cutoffs``: they read
#: the window their caller passes) or are the row itself.
DEFINES = frozenset({'lambda/shared/source_policy.py', 'lambda/shared/retention.py', 'lambda/shared/retention_defaults.py'})


def _is_test(path: Path) -> bool:
    parts = path.parts
    return ('test' in parts or 'tests' in parts or 'e2e' in parts or path.name.startswith('test_')
            or '.test.' in path.name or 'node_modules' in parts or '__pycache__' in parts)


def _matching() -> set[str]:
    found = set()
    for root in _ROOTS:
        for path in (_APP / root).rglob('*'):
            if (path.suffix in _SUFFIXES and path.is_file() and not _is_test(path.relative_to(_APP))
                    and _NAMES.search(path.read_text(encoding='utf-8', errors='replace'))):
                found.add(path.relative_to(_APP).as_posix())
    return found


def test_every_file_naming_a_window_is_in_one_of_the_two_lists():
    assert _matching() - SWITCHED - NO_WINDOW == set()


def test_every_listed_file_still_names_a_window():
    assert (SWITCHED | NO_WINDOW) - _matching() == set()


def test_the_two_lists_do_not_overlap():
    assert set() == SWITCHED & NO_WINDOW


def test_the_deployment_window_merge_is_gone():
    stale = {name for name in _matching()
             if re.search(r'with_deployment_window|_DEPLOYMENT_WINDOW', (_APP / name).read_text(encoding='utf-8'))}
    assert stale == set()


def test_every_switched_python_file_is_a_reader_or_a_definition():
    assert {name for name in SWITCHED if name.endswith('.py')} == set(REACHES) | DEFINES


def test_every_switched_python_reader_uses_its_platform_row_reader():
    missing = {name: symbol for name, symbol in REACHES.items()
               if symbol not in (_APP / name).read_text(encoding='utf-8')}
    assert missing == {}
