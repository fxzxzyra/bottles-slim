# Development guide

Start with the build commands and dependencies in [README.md](../README.md). Use Meson to build and run tests; do not invoke pytest directly, because the suites depend on the configured package, resources and schemas.

## Build verification

The build environment needs the dependencies listed in README.md, plus pytest, Xvfb, dbus-run-session and Mesa software rendering. Python dependencies come from requirements.txt and requirements.dev.txt; GI typelibs and native libraries come from the build environment.

```sh
meson setup build --prefix=/usr -Dtests=true
meson compile -C build
meson test -C build --print-errorlogs
```

For an existing build directory, enable tests with `meson configure build -Dtests=true`. Select a prepared Python interpreter with `-Dpython_interpreter=/absolute/path/to/python` when configuring the build. Meson uses that interpreter for both installation and tests.

Meson runs the installation, backend, frontend, FVS and downstream suites. The installation smoke test imports the staged CLI module and loads its packaged resources. It does not modify the host installation. Python modules use Meson's installation mapping; see [Linux layout](linux-layout.md).

Missing dependencies, failures and process crashes remain failures. Unhandled thread and unraisable exceptions fail tests; frontend tests also capture PyGObject callback exceptions. JUnit reports are under `build/meson-logs/pytest-*.xml`, with the complete log in `build/meson-logs/testlog.txt`. Record the tested commit and failure details rather than only a passing count.

GUI tests use a virtual display, private D-Bus session, isolated HOME/XDG directories and software rendering. Physical GPU and real Wine application testing are separate from the general suites. FVS tests exercise the Python wrapper, cancellation and locking with a controlled subprocess boundary; they do not prove end-to-end operation of the real fvs2 executable. vkbasalt-cli is optional: its absence disables only vkBasalt configuration editing. General tests do not require downloading Wine runners or Windows programs.

## Continuous integration

The Tests workflow runs on every branch or tag push, pull request and manual dispatch. It uses `ubuntu-latest` and the Flathub GNOME 51 container to build `build-aux/com.usebottles.bottles.Devel.json` directly with Flatpak Builder. The manifest enables Meson tests and runs them against the installed package through the `installed` test setup. Build or test failures fail the job; Meson logs and JUnit reports are retained as workflow artifacts even after failure.

## Test scope

Reuse upstream tests for retained upstream behavior, adapting fixtures and calls to downstream interfaces where necessary. The downstream application determines expected behavior; do not change its design to satisfy an upstream test.

Add downstream tests for important behavior upstream does not cover: container identity and storage, component installation, native integrations and asynchronous operation failures. Keep the implementation under test real and replace external boundaries such as network requests and Wine subprocesses. Isolate files, settings, signals and workers between cases.

Avoid duplicate coverage, exact UI wording, visual layout snapshots, framework self-tests and assertions that repeat configuration values. Keep generic translation source, catalog and format checks instead of lists of specific UI messages.

## Flatpak development

The development manifest is `build-aux/com.usebottles.bottles.Devel.json`. Its runtime, permissions, extensions and application dependencies follow the release packaging. Development adds the Devel application ID/profile, local checkout source and offline test dependencies.

```sh
flatpak-builder --user --install-deps-from=flathub --force-clean --keep-build-dirs \
  --install build-dir build-aux/com.usebottles.bottles.Devel.json
flatpak run com.usebottles.bottles.Devel
```

Building the manifest also runs its Meson tests. Kept build directories contain logs under `.flatpak-builder/build/bottles*/_flatpak_build/meson-logs/`. After installing a native build, `meson test -C build --setup=installed --print-errorlogs` selects that installation instead of the build-tree package.

When Python requirements change, regenerate `build-aux/pypi-deps.yaml` or `build-aux/test-deps.json` using Flatpak dependency-generation tooling configured for the manifest's SDK and runtime. Test dependencies must match requirements.dev.txt; include their transitive dependencies. Review package versions, source URLs and checksums before building.

## Translations

Submit downstream translation changes to this repository. Upstream Weblate translations belong to the official project and do not automatically include downstream strings.

Keep `po/POTFILES` sorted and update it when translatable source files are added, moved or removed. Include the Blueprint sources and data templates used by the current build. `po/LINGUAS` lists shipped languages; keep corresponding `.po` files and the frontend language selector consistent.

After configuring a build, regenerate translation files with Meson:

```sh
meson compile -C build com.usebottles.bottles-pot
meson compile -C build com.usebottles.bottles-update-po
```

Remove obsolete entries after merging (for each actual `.po` file, excluding symlink aliases):

```sh
msgattrib --no-obsolete --output-file=po/<language>.po po/<language>.po
```

Review generated changes before committing. New or changed interface messages need usable translations in every supported language; empty or fuzzy entries are unfinished. Keep only messages used by the current sources, preserve valid translations and check contexts, plurals and format placeholders. Do not replace catalogs with unrelated upstream versions.

## Version metadata

The application version comes from `project(version:)` in `meson.build`; keep the root `VERSION` file in sync. Release notes belong in `data/com.usebottles.bottles.metainfo.xml.in`. A version change should describe the actual downstream release rather than imply it is an official upstream package.

UI terminology distinguishes the Bottles application name, Wine containers (prefixes), and configuration presets such as Application, Gaming and Custom. Keep software and component names unchanged. Translate technical concepts by their meaning in each language; do not translate a Wine container as a glass bottle. Runtime statistics measure program usage, including applications and games, rather than media playback.

Automated translation checks verify source coverage, catalog syntax and interpolation arguments. All supported languages must receive actual, non-fuzzy translations when UI strings change. Review completeness and terminology with catalog changes rather than maintaining fixed UI-text test lists.

The native gettext integration test uses `localedef` to compile a message-only locale in its temporary directory, alongside a real French MO catalog. It sets `LOCPATH` only for the test subprocess and requires no installed regional language pack. Both Python gettext and GTK must load the translation; `C` and `C.UTF-8` deliberately disable native gettext translations.
