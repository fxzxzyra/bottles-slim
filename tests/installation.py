#!/usr/bin/env python3
"""Meson integration test of the actual staged Python/resource installation."""

import configparser
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    build, package_root, data_root = map(Path, sys.argv[1:4])
    expected_version = sys.argv[4]
    resources = data_root / "bottles/resources"
    runners = data_root / "bottles/runners"
    with tempfile.TemporaryDirectory(prefix="bottles-installation-") as directory:
        stage = Path(directory)
        subprocess.run([
            "meson", "install", "-C", str(build), "--no-rebuild", "--destdir", str(stage),
        ], check=True)
        installed = json.loads(subprocess.check_output([
            "meson", "introspect", "--installed", str(build),
        ], text=True))
        staged_package = stage / package_root.relative_to("/")
        staged_resources = stage / resources.relative_to("/")
        expected_init = str(package_root / "bottles/__init__.py")
        if expected_init not in installed.values():
            raise RuntimeError("Bottles package is absent from Python's installation mapping")
        source_root = Path(__file__).resolve().parents[1]
        for source in (source_root / "bottles").rglob("*.py"):
            relative = source.relative_to(source_root)
            if "tests" in relative.parts or relative == Path("bottles/frontend/bottles.py"):
                continue
            if not (staged_package / relative).is_file():
                raise RuntimeError(f"Missing installed Python module: {relative}")
        for name in ("bottles.gresource", "data.gresource", "eagle-intel.sqlite", "eagle.yar"):
            if not (staged_resources / name).is_file():
                raise RuntimeError(f"Missing installed resource: {name}")
        if list(staged_resources.parent.rglob("*.py")):
            raise RuntimeError("Python modules were installed as shared application data")
        desktops = [Path(destination) for destination in installed.values()
                    if destination.endswith(".desktop")]
        if len(desktops) != 1:
            raise RuntimeError("The installed application desktop entry is missing or ambiguous")
        desktop = configparser.ConfigParser(interpolation=None)
        desktop.read(stage / desktops[0].relative_to("/"))
        entry = desktop["Desktop Entry"]
        name = entry["Name"]
        if name not in ("Bottles", "Bottles (Development)"):
            raise RuntimeError("The application name was translated or replaced")
        if any(value != name for key, value in entry.items() if key.startswith("name[")):
            raise RuntimeError("A localized desktop name replaces the Bottles brand")
        staged_schemas = stage / (data_root / "glib-2.0/schemas").relative_to("/")
        subprocess.run([
            "glib-compile-schemas", "--strict", str(staged_schemas),
        ], check=True)
        environment = dict(
            os.environ, PYTHONPATH=str(staged_package),
            GSETTINGS_SCHEMA_DIR=str(staged_schemas), GSETTINGS_BACKEND="memory",
        )
        subprocess.run([
            sys.executable, "-c",
            "from pathlib import Path; import bottles; "
            "from bottles.backend import params; "
            "from bottles.frontend import params as frontend; "
            "from bottles.frontend.cli import cli; "
            "import sys; "
            "assert Path(cli.__file__).resolve() == Path(sys.argv[1]).parent / 'frontend/cli/cli.py'; "
            "assert Path(bottles.__file__).resolve() == Path(sys.argv[1]).resolve(); "
            "assert params.PKGDATADIR == sys.argv[2]; "
            "assert params.SYSTEM_RUNNERS_DIR == sys.argv[3]; "
            "assert params.APP_VERSION == frontend.APP_VERSION == sys.argv[4]; "
            "assert '@' not in frontend.APP_ID + frontend.APP_VERSION",
            str(staged_package / "bottles/__init__.py"), str(resources), str(runners),
            expected_version,
        ], cwd=stage, env=environment, check=True)
        version = subprocess.check_output([
            sys.executable, "-m", "bottles.frontend.cli.cli", "--version",
        ], cwd=stage, env=environment, text=True).strip()
        if version != "Bottles " + expected_version:
            raise RuntimeError(
                f"Installed CLI version mismatch: expected 'Bottles {expected_version}', got {version!r}"
            )


if __name__ == "__main__":
    main()
