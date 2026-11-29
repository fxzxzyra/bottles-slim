from types import SimpleNamespace

import pytest

from bottles.backend.models.config import BottleConfig
from bottles.frontend.windows.envvars import EnvironmentVariablesDialog


@pytest.fixture
def editor():
    config = BottleConfig(Environment_Variables={"OLD_NAME": "original"})

    def update_config(*, config, key, value, scope, remove=False):
        values = getattr(config, scope)
        if remove:
            del values[key]
        else:
            values[key] = value

    window = SimpleNamespace(manager=SimpleNamespace(update_config=update_config))
    dialog = EnvironmentVariablesDialog(window, config)
    return dialog, config


def variable_row(dialog):
    # Locate our own EntryRow in the group's public row container.
    from bottles.frontend.windows.envvars import EnvironmentVariableEntryRow

    def descendants(widget):
        child = widget.get_first_child()
        while child is not None:
            yield child
            yield from descendants(child)
            child = child.get_next_sibling()

    return next(child for child in descendants(dialog.group_vars)
                if isinstance(child, EnvironmentVariableEntryRow))


def test_variable_rename_keeps_assignment_values_and_updates_the_row(editor):
    dialog, config = editor
    row = variable_row(dialog)
    assert row.get_title() == "OLD_NAME"
    row.set_text("NEW_NAME=value=with=equals")
    row.emit("apply")
    assert config.Environment_Variables == {"NEW_NAME": "value=with=equals"}
    assert row.get_title() == "NEW_NAME"
    row.btn_remove.emit("clicked")
    assert config.Environment_Variables == {}
    assert row.get_parent() is None


@pytest.mark.parametrize("text", ["INVALID-NAME=value", "WINEDLLOVERRIDES=x", "no_assignment"])
def test_invalid_assignment_does_not_replace_an_existing_variable(editor, text):
    dialog, config = editor
    row = variable_row(dialog)
    row.set_text(text)
    row.emit("apply")
    assert config.Environment_Variables == {"OLD_NAME": "original"}
    assert row.get_title() == "OLD_NAME"


def test_add_variable_clears_empty_state_and_keeps_an_empty_value(editor):
    dialog, config = editor
    row = variable_row(dialog)
    row.btn_remove.emit("clicked")
    assert dialog.group_vars.get_description()
    dialog.entry_new_var.set_text("EMPTY=")
    dialog.entry_new_var.emit("apply")
    assert config.Environment_Variables == {"EMPTY": ""}
    assert not dialog.group_vars.get_description()
    assert variable_row(dialog).get_title() == "EMPTY"
