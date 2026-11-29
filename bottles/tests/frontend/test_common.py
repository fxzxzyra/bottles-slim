# ruff: noqa: E402

from types import SimpleNamespace

import pytest


from bottles.backend.utils.manager import ManagerUtils
from bottles.frontend.utils.common import format_runner_name
from bottles.frontend.views.bottle_preferences import PreferencesView


@pytest.mark.parametrize("flatpak", [False, True])
def test_system_source_is_independent_of_packaging(monkeypatch, runner_factory, flatpak):
    from dataclasses import replace
    from bottles.backend.utils.runners import RunnerRegistry

    info = runner_factory("system-wine", "system")
    RunnerRegistry.entries[info.identifier] = replace(info, version="wine-11.0")
    if flatpak:
        monkeypatch.setenv("FLATPAK_ID", "com.usebottles.bottles")
    else:
        monkeypatch.delenv("FLATPAK_ID", raising=False)
    assert format_runner_name(info.identifier) == "System · system-wine (wine-11.0)"


def test_runner_dropdown_uses_display_names_without_changing_ids(
    monkeypatch, runner_factory, iterate_until, widget_texts,
):
    runner_factory("system-wine", "system")
    runner_factory("soda-11.0-3")
    monkeypatch.setenv("FLATPAK_ID", "com.usebottles.bottles")
    monkeypatch.setattr(ManagerUtils, "get_languages", lambda: [])
    manager = SimpleNamespace(
        runners_available=["system-wine", "soda-11.0-3"],
        d7vk_available=[],
        dxvk_available=["dxvk-3.0", "dxvk-3.1"],
        vkd3d_available=[],
        nvapi_available=[],
        latencyflex_available=[],
    )
    from bottles.backend.models.config import BottleConfig
    from bottles.frontend.views import bottle_preferences

    monkeypatch.setattr(bottle_preferences.GPUUtils, "is_gpu", lambda _vendor: False)
    monkeypatch.setattr(bottle_preferences.VulkanUtils, "check_support", lambda: False)
    monkeypatch.setattr(bottle_preferences.DisplayUtils, "display_server_type", lambda: "x11")
    monkeypatch.setattr(bottle_preferences.RuntimeManager, "get_runtimes", lambda _category: False)
    details = SimpleNamespace(window=SimpleNamespace(manager=manager), queue=object())
    view = PreferencesView(details, BottleConfig(Runner="system-wine"))
    view.update_combo_components()

    labels = [view.str_list_runner.get_string(index) for index in range(view.str_list_runner.get_n_items())]
    assert labels == ["System · system-wine", "User · soda-11.0-3"]
    assert view._runner_ids == ["system-wine", "soda-11.0-3"]
    assert manager.runners_available[0] == "system-wine"

    from gi.repository import Gtk

    def descendants(widget):
        child = widget.get_first_child()
        while child is not None:
            yield child
            yield from descendants(child)
            child = child.get_next_sibling()

    window = Gtk.Window(default_width=800, default_height=1000)
    window.set_child(view)
    window.present()
    try:
        for row in (view.combo_runner, view.combo_dxvk):
            iterate_until(row.get_mapped)
            row.activate()
            popover = next(w for w in descendants(row) if isinstance(w, Gtk.Popover))
            iterate_until(popover.get_mapped)
            selected = row.get_selected_item().get_string()

            def selected_marker():
                return [w for w in descendants(popover)
                        if isinstance(w, Gtk.Image)
                        and w.get_icon_name() == "object-select-symbolic"
                        and w.get_opacity() == 1.0]

            iterate_until(lambda: bool(selected_marker()))
            markers = selected_marker()
            assert len(markers) == 1
            assert selected in widget_texts(markers[0].get_parent())
            label = markers[0].get_parent().get_first_child()
            assert label.get_wrap()
            assert label.get_tooltip_text() == selected
            popover.popdown()
            iterate_until(lambda: not popover.get_visible())
    finally:
        window.destroy()
