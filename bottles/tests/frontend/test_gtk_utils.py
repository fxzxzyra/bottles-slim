# ruff: noqa: E402

import pytest
from gi.repository import Adw, Gtk

from bottles.frontend.utils.gtk import GtkUtils


def descendants(widget):
    yield widget
    child = widget.get_first_child()
    while child is not None:
        yield from descendants(child)
        child = child.get_next_sibling()


def checkmarks(popover):
    return {
        icon.get_parent().get_first_child().get_text(): icon.get_opacity()
        for icon in descendants(popover)
        if isinstance(icon, Gtk.Image)
        and icon.get_icon_name() == "object-select-symbolic"
    }


@pytest.fixture
def selector(iterate_until):
    row = Adw.ComboRow(model=Gtk.StringList.new(["first", "second"]))
    row.set_list_factory(GtkUtils.create_version_list_factory(row))
    group = Gtk.ListBox()
    group.append(row)
    window = Gtk.Window(default_width=420, default_height=180)
    window.set_child(group)
    window.present()
    iterate_until(row.get_mapped)
    row.activate()
    popover = next(w for w in descendants(row) if isinstance(w, Gtk.Popover))
    iterate_until(lambda: popover.get_mapped() and len(checkmarks(popover)) == 2)
    try:
        yield row, popover
    finally:
        popover.popdown()
        window.destroy()


def test_version_popup_marks_the_current_selection(selector, iterate_until):
    row, popover = selector
    assert checkmarks(popover) == {"first": 1.0, "second": 0.0}
    row.set_selected(1)
    iterate_until(lambda: checkmarks(popover) == {"first": 0.0, "second": 1.0})


def test_version_popup_rebinds_to_a_replacement_model(selector, iterate_until):
    row, popover = selector
    row.set_model(Gtk.StringList.new(["replacement", "other"]))
    popover.popup()
    iterate_until(lambda: checkmarks(popover) == {"replacement": 1.0, "other": 0.0})


def test_long_version_names_wrap_instead_of_being_ellipsized(selector, iterate_until):
    row, popover = selector
    name = "wine-" + "long-runner-name-" * 12 + "11.23"
    row.set_model(Gtk.StringList.new([name, "other"]))
    popover.popup()
    iterate_until(lambda: name in checkmarks(popover))
    label = next(w for w in descendants(popover)
                 if isinstance(w, Gtk.Label) and w.get_text() == name)
    iterate_until(lambda: label.get_mapped() and label.get_layout().get_line_count() > 1)
    assert not label.get_layout().is_ellipsized()
    assert label.get_width() <= popover.get_width()
    assert label.get_tooltip_text() == name
