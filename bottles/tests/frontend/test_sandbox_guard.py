from types import SimpleNamespace

import pytest
from gi.repository import Adw

from bottles.frontend.utils import sandbox_guard


def test_launch_resolves_accessible_portal_path(monkeypatch):
    portal_path = "/run/user/1000/doc/document-id/Game.exe"
    host_path = "/home/user/Games/Game/Game.exe"
    launches = []
    config = SimpleNamespace(Parameters=SimpleNamespace(sandbox=False))
    monkeypatch.setattr(
        sandbox_guard.ManagerUtils,
        "resolve_portal_path",
        lambda path: host_path if path == portal_path else path,
    )

    sandbox_guard.guard_sandbox_launch(
        object(), config, portal_path, lambda *args: launches.append(args)
    )

    assert launches == [(None, host_path)]


@pytest.mark.parametrize("cancel", [False, True])
def test_copy_progress_closes_and_honors_cancel_after_copy_finishes(
    tmp_path, monkeypatch, respond_to_alert, iterate_until, cancel,
):
    source = tmp_path / "program.exe"
    source.write_bytes(b"program contents")
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    tasks = []
    launches = []
    monkeypatch.setattr(sandbox_guard.ManagerUtils, "get_bottle_path", lambda _config: str(prefix))
    monkeypatch.setattr(sandbox_guard, "RunAsync", lambda worker, callback: tasks.append((worker, callback)))
    window = Adw.Window()
    window.present()
    try:
        sandbox_guard._copy_into_bottle(window, object(), str(source), lambda *args: launches.append(args))
        iterate_until(lambda: window.get_visible_dialog().get_mapped())
        worker, done = tasks.pop()
        copied = worker()
        assert copied is not None
        if cancel:
            # The I/O worker finished, but its UI completion is still queued.
            respond_to_alert(window, "cancel")
        done(copied, None)
        iterate_until(lambda: window.get_visible_dialog() is None)
        staged = prefix / sandbox_guard.STAGING_DIR_NAME / source.name
        if cancel:
            assert launches == []
            assert not staged.exists()
        else:
            assert launches == [(None, str(staged))]
            assert staged.read_bytes() == source.read_bytes()
    finally:
        window.destroy()
