from types import SimpleNamespace

import pytest
from gi.repository import Adw

from bottles.backend.models.config import BottleConfig
from bottles.frontend.views import bottle_details
from bottles.frontend.views.bottle_details import BottleView


@pytest.fixture
def harness(monkeypatch, iterate_until):
    events = []
    callbacks = []
    window = Adw.Window()
    window.page_list = SimpleNamespace(
        disable_bottle=lambda _config: events.append("navigate"),
        update_bottles_list=lambda: events.append("refresh"),
    )

    def run_async(operation, **kwargs):
        events.append("delete" if operation is view.manager.delete_bottle else "forget")
        callbacks.append(kwargs["callback"])

    monkeypatch.setattr(bottle_details, "RunAsync", run_async)
    view = SimpleNamespace(
        config=BottleConfig(Name="Container"),
        manager=SimpleNamespace(
            delete_bottle=lambda **_kwargs: None,
            forget_bottle=lambda **_kwargs: None,
        ),
        window=window,
    )
    window.present()
    iterate_until(window.get_mapped)
    try:
        yield view, events, callbacks
    finally:
        window.destroy()


def test_delete_closes_confirmation_and_schedules_deletion(harness, respond_to_alert, iterate_until):
    view, events, callbacks = harness
    BottleView._BottleView__confirm_delete(view, None)
    respond_to_alert(view.window, "ok")
    iterate_until(lambda: "navigate" in events)
    assert view.window.get_visible_dialog() is None
    assert events == ["delete", "navigate"]
    assert len(callbacks) == 1


def test_cancelling_delete_preserves_the_container(harness, respond_to_alert):
    view, events, callbacks = harness
    BottleView._BottleView__confirm_delete(view, None)
    respond_to_alert(view.window, "cancel")
    assert events == []
    assert callbacks == []


def test_delete_refreshes_list_from_async_callback(harness, respond_to_alert, iterate_until):
    view, events, callbacks = harness
    BottleView._BottleView__confirm_delete(view, None)
    respond_to_alert(view.window, "ok")
    iterate_until(lambda: bool(callbacks))
    assert "refresh" not in events
    callbacks[0](True, None)
    assert events[-1] == "refresh"


def test_forget_uses_registration_operation_without_deleting_files(harness, respond_to_alert, iterate_until):
    view, events, callbacks = harness
    BottleView._BottleView__confirm_delete(view, None)
    respond_to_alert(view.window, "forget")
    iterate_until(lambda: bool(callbacks))
    assert events == ["forget", "navigate"]
