"""7.542.00's ConflictError path in ``clear_plugin_values`` (scripts/workspaces/migrate_copy.py), M3's delta mirroring a
cleared plugin (7.549.00, a review's nit): the re-read still holds what was judged, then the delete's transaction
loses to another writer's save. Its own file, so the mirror file's accepted entries keep their digest."""

from __future__ import annotations

from typing import Any

from shared.plugin_configs import save_configs
from shared.test import test_migrate_copy_plugins as plugins
from shared.test.test_migrate_copy_delta_mirror import _history, _row, script  # noqa: F401  (the fixture)
from shared.test.test_migrate_copy_delta_settings import _delta, _set_secret, ios_copied  # noqa: F401  (the fixture)


def test_a_list_saved_between_the_re_read_and_the_delete_stops_the_clear_and_keeps_both(
        script, ios_copied, monkeypatch):  # noqa: F811
    """The re-read still holds what was judged, then another writer saves a list before the delete's transaction:
    its condition fails (``ConflictError``), the step stops as ``plugin_differs``, and nothing is deleted: neither the
    new list (no history row of the migration's) nor the credentials."""
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('app_reviews_ios_')})
    real = script.delete_configs
    raced: list[str] = []

    def saved_first(view: Any, plugin: str, **kwargs: Any) -> None:
        save_configs(view, plugin, '[{"id": "a9"}]', replaced=_row(view, plugin), updated_by='someone')
        raced.append(plugin)
        real(view, plugin, **kwargs)

    monkeypatch.setattr(script, 'delete_configs', saved_first)
    credentials = plugins._parameter(ios_copied, 'app_reviews_ios')
    assert credentials is not None

    report = plugins._run(script, _delta(ios_copied.store))

    assert raced == ['app_reviews_ios']
    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'app_reviews_ios')
    assert (plugins._config(ios_copied, 'app_reviews_ios'), plugins._parameter(ios_copied, 'app_reviews_ios')) == (
        '[{"id": "a9"}]', credentials)
    assert [row['superseded_by_sub'] for row in _history(ios_copied, 'app_reviews_ios')] == ['someone']
