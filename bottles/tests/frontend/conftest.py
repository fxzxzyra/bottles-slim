"""Frontend tests use the resources built for this checkout, independently of /app."""

import os
from pathlib import Path

import gi
import pytest

for namespace, version in (("Gtk", "4.0"), ("Adw", "1"), ("GtkSource", "5"),
                           ("Xdp", "1.0"), ("XdpGtk4", "1.0")):
    gi.require_version(namespace, version)

from gi.repository import Adw, Gio  # noqa: E402

for variable in ("BOTTLES_TEST_RESOURCE", "BOTTLES_TEST_DATA_RESOURCE"):
    filename = os.environ.get(variable)
    if not filename or not Path(filename).is_file():
        raise pytest.UsageError(f"{variable} must point to a built resource; use meson test -C build with -Dtests=true")
    Gio.resources_register(Gio.Resource.load(filename))

Adw.init()


@pytest.fixture(autouse=True)
def fail_on_gtk_callback_exception(monkeypatch):
    """PyGObject reports callback exceptions to excepthook instead of raising."""
    import sys
    import traceback

    from bottles.backend.globals import Paths

    Path(Paths.state).mkdir(parents=True, exist_ok=True)
    errors = []
    monkeypatch.setattr(
        sys, "excepthook",
        lambda kind, value, tb: errors.append("".join(traceback.format_exception(kind, value, tb))),
    )
    yield
    assert not errors, "Unhandled GTK callback exception:\n" + "\n".join(errors)


@pytest.fixture
def iterate_until():
    """Dispatch real GLib sources; bound waits instead of guessing a sleep."""
    import time
    from gi.repository import GLib

    def iterate(predicate, timeout=5):
        context = GLib.MainContext.default()
        deadline = time.monotonic() + timeout
        while not predicate():
            assert time.monotonic() < deadline, "GLib condition did not become true"
            context.iteration(False)
            time.sleep(0.001)

    return iterate


@pytest.fixture
def widget_texts():
    """Read rendered label text through real GTK child widgets."""
    from gi.repository import Gtk

    def collect(widget):
        result = [widget.get_text()] if isinstance(widget, Gtk.Label) else []
        child = widget.get_first_child()
        while child is not None:
            result.extend(collect(child))
            child = child.get_next_sibling()
        return result

    return collect


@pytest.fixture
def respond_to_alert(iterate_until):
    from gi.repository import Gtk

    def descendants(widget):
        child = widget.get_first_child()
        while child is not None:
            yield child
            yield from descendants(child)
            child = child.get_next_sibling()

    def respond(window, response):
        dialog = window.get_visible_dialog()
        assert isinstance(dialog, Adw.AlertDialog)
        iterate_until(dialog.get_mapped)
        button = next(
            child for child in descendants(dialog)
            if isinstance(child, Gtk.Button)
            and child.get_label() == dialog.get_response_label(response)
        )
        responses = []
        dialog.connect("response", lambda _dialog, value: responses.append(value))
        button.emit("clicked")
        iterate_until(lambda: responses == [response] and window.get_visible_dialog() is not dialog)
        return dialog

    return respond
