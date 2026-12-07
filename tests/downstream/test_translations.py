"""Keep runtime messages extractable when UI source files move or are added."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_all_python_and_blueprint_translation_sources_are_listed():
    listed = set((ROOT / "po/POTFILES").read_text().splitlines())
    missing = []
    for directory in ("bottles/backend", "bottles/frontend"):
        for path in (ROOT / directory).rglob("*"):
            if path.suffix not in (".py", ".blp"):
                continue
            source = path.read_text()
            if path.suffix == ".blp":
                translated = "_(" in source
            else:
                translated = any(
                    isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in ("_", "gettext", "ngettext", "pgettext", "npgettext")
                    for node in ast.walk(ast.parse(source))
                )
            if translated and path.relative_to(ROOT).as_posix() not in listed:
                missing.append(path.relative_to(ROOT).as_posix())
    assert missing == []


def _catalog_entries(path):
    import re

    entries = {}
    data, field = {}, None
    def finish():
        if "msgid" not in data:
            return
        key = (data.get("msgctxt"), data["msgid"])
        assert key not in entries, (path, key)
        entries[key] = dict(data)
    for line in path.read_text().splitlines() + [""]:
        assert not line.startswith("#~"), f"Obsolete translation in {path}"
        if not line:
            finish()
            data, field = {}, None
        elif line.startswith("#,"):
            data.setdefault("_flags", []).extend(flag.strip() for flag in line[2:].split(","))
        elif line.startswith("#"):
            continue
        elif line.startswith('"'):
            assert field is not None, path
            data[field] += ast.literal_eval(line)
        else:
            match = re.fullmatch(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?) (".*")', line)
            assert match, (path, line)
            field = match[1]
            data[field] = ast.literal_eval(match[2])
    return entries


def test_translated_format_arguments_match_the_message():
    import re
    import string

    def braces(value):
        return sorted(str(name) for _, name, _, _ in string.Formatter().parse(value) if name is not None)

    for path in sorted((ROOT / "po").glob("*.po")):
        if path.is_symlink():
            continue
        for key, entry in _catalog_entries(path).items():
            if not key[1]:
                continue
            for field, value in entry.items():
                if not field.startswith("msgstr") or not value:
                    continue
                source = entry.get("msgid_plural", key[1]) if field not in ("msgstr", "msgstr[0]") else key[1]
                assert braces(source) == braces(value), (path, key, field)
                assert re.findall(r"%(?:\([^)]+\))?[sdf]", source) == re.findall(r"%(?:\([^)]+\))?[sdf]", value), (path, key, field)
