#!/usr/bin/env python3
"""Smoke-test the staged CLI module and packaged resources."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    build, package_root, data_root = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="bottles-installation-") as directory:
        stage = Path(directory)
        subprocess.run([
            "meson", "install", "-C", str(build), "--no-rebuild", "--destdir", str(stage),
        ], check=True)
        package = stage / package_root.relative_to("/")
        data = stage / data_root.relative_to("/")
        schemas = data / "glib-2.0/schemas"
        # Meson skips post-install hooks when DESTDIR is set.
        subprocess.run(["glib-compile-schemas", "--strict", str(schemas)], check=True)
        environment = dict(
            os.environ, PYTHONPATH=str(package),
            GSETTINGS_SCHEMA_DIR=str(schemas), GSETTINGS_BACKEND="memory",
        )
        subprocess.run([
            sys.executable, "-c", """
import sys
from pathlib import Path
from gi.repository import Gio
from bottles.frontend.cli import cli

assert Path(cli.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve())
for name in ("bottles.gresource", "data.gresource"):
    Gio.Resource.load(str(Path(sys.argv[2]) / name))
""", str(package), str(data / "bottles/resources"),
        ], cwd=stage, env=environment, check=True)


if __name__ == "__main__":
    main()
