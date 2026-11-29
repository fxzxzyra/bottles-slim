from gi.repository import Adw, Gtk, GtkSource

from bottles.frontend.windows.generic import SourceDialog


def test_source_view_follows_light_and_dark_appearance():
    manager = Adw.StyleManager.get_default()
    original = manager.get_color_scheme()
    window = Gtk.Window()
    dialog = None
    try:
        manager.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        dialog = SourceDialog(window, "Source", "key: value")
        content = dialog.get_content()
        assert isinstance(content.get_first_child(), Adw.HeaderBar)
        view = content.get_last_child().get_child()
        assert isinstance(view, GtkSource.View)
        buffer = view.get_buffer()
        assert buffer.get_style_scheme().get_id() == "Adwaita"
        manager.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        assert buffer.get_style_scheme().get_id() == "Adwaita-dark"
        manager.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        assert buffer.get_style_scheme().get_id() == "Adwaita"
        assert buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False) == "key: value"
    finally:
        if dialog is not None:
            dialog.destroy()
        window.destroy()
        manager.set_color_scheme(original)
