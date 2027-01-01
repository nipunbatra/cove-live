# Native desktop and Cove UI 0.17

Files, Settings and Software use [Kula and Tantu UI 0.5.0](../TANTU.md). Its three workspace packages are in [kit/](kit/).

Cove uses [Blood UI](https://github.com/anomalyco/blood/tree/v0.0.27/pkg/ui) on Linux. One ARM64 program is hard-linked under each app name so Openbox sees distinct window classes. It draws through wgpu-native and Mesa. The native windows run without a GTK or browser rendering layer. GIO and GdkPixbuf still support Linux desktop discovery and icon loading.

## Blood workspace

| Member | Role |
| --- | --- |
| [coveui](blood-ui/) | Shared library with its own manifest, public controls, palette and component tests |
| [kula, kula.desktop and tantu](kit/) | Selection, collection layout, searchable commands, pickers and sheets |
| [listlab](listlab/) | Standalone virtual list for the Linux timing probe |
| [gallery](gallery/main.blood) | Standalone native app that exercises the library without desktop services |
| [cove](src/) | Desktop, panels and application windows, with access to Linux services |

The [Cove UI guide](blood-ui/README.md) shows how to run a focused test or build the gallery. CoveKit in [native](../native/) provides the separate model and search library.

## Window layout and services

- [Toolbar components](blood-ui/toolbar.blood) provide text labels, selected states and dividers. The [Cove adapter](src/toolbar.blood) binds the components to window actions in twelve clients. Gallery keeps its independent message type and Openbox frame. The passive panels have separate layouts.
- [Desktop](src/desktop.blood) chooses image slots and the initial scene capacity per app. The menu bar, Dock and widget return unused glibc pages after a burst of updates. The [session host](../guest/native/session.py) keeps large allocations in those three processes separate from the main heap. See the [measurements](../docs/AUDIT.md).
- [Syntax highlighting](src/highlight.blood) tokenizes one visible line at a time with a bounded number of colored segments. It does not parse full programs or track multiline strings. [Tests](src/release_tests.blood) cover Unicode boundaries, strings and comments.
- [Discovery](../guest/native/discovery.py) appends live text matches under a lock. Each query has its own cancellation event. Only the active worker may publish a result. Duplicate targets are skipped so late results leave the current target in place.

- [chrome.blood](blood-ui/chrome.blood) defines reusable controls. [window.blood](src/window.blood) lays out the toolbar and sidebar. [frame.py](../guest/native/frame.py) resolves the window by the PID of its Blood client, then applies drag, resize, minimize and maximize requests through X11 and Openbox.
- [inspector.blood](src/inspector.blood) draws the selected item and counts entries on the current page. [locations.py](../guest/native/locations.py) stores validated home-relative tab and search records. [path_index.py](../guest/native/path_index.py) builds the optional name cache on demand. The existing Blood matcher scores the resulting candidates.
- [access.blood](src/access.blood) builds an opt-in semantic tree for Files. [access.c](access.c) is the separate Linux ATK process. It never draws the controls.
- [narration.blood](src/narration.blood) selects the announcement for a window. The guest sends that text through stdin to one eSpeak NG process per speaking window. This explicit shortcut works independently of accessibility metadata.

## Where a click goes

1. [session.py](../guest/native/session.py) starts the application service as the guest user and passes one end of a private Unix socket pair to the Blood executable.
2. [main.blood](src/main.blood) decodes the window and theme. Files, Settings and Software use the shared [window components](src/window.blood) and [CoveKit library](../native/src/). Other apps use the [desktop event loop](src/desktop.blood). A panel sets its X11 role before it becomes visible so it can leave focus in the active application.
3. [shell.blood](src/shell.blood) draws the Dock, menus, launcher, Today, banners and history. The [panel adapter](../guest/native/panels.py) reads X11 state and dispatches actions. [alerts.py](../guest/native/alerts.py) implements the desktop notification service and stores recent entries in SQLite.
4. [editor.blood](src/editor.blood) owns selection, caret movement, history and rendering. [tools.blood](src/tools.blood) handles terminal key input, terminal screen layout and Preview controls. [services.py](../guest/native/services.py) adapts file I/O, Bash, pyte, Pillow and Poppler to these windows.
5. [calendar.blood](src/calendar.blood) shares its Gregorian grid with Today. [calculator.blood](src/calculator.blood) supplies keyboard and button arithmetic plus the launcher parser. [monitor.blood](src/monitor.blood) maintains sample histories and ranks and filters processes. [instruments.py](../guest/native/instruments.py) supplies the local date, SQLite storage and Linux counters. Control Center shares the settings and notification services.
6. [files.blood](src/files.blood) draws the tab strip, paths and folder views. [files.py](../guest/native/files.py) snapshots per-tab state and shares one clipboard per window. [discovery.py](../guest/native/discovery.py) searches in the background and rejects stale matches before opening a file.
7. [overview.blood](src/overview.blood) displays four desks and handles window selection. [spaces.py](../guest/native/spaces.py) checks the current X11 client before activation or transfer. Snapshots stay in memory for one Overview session.
8. [channel.c](channel.c) carries bounded packets. The application reads images as chunks of at most 65,536 bytes and uploads the pixels as a native texture. A no-change response avoids invalidating the scene on an idle tick.

The earlier web interface remains an optional application. It uses its existing loopback service and WebAssembly. The Mac launcher uses Swift and Apple Virtualization.

## Change and test

The ISO build uses the binaries under [guest/native](../guest/native/). Work on a source copy. Start with [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27). The compiler reports version 0.0.27. The [package lock](package.lock) pins the UI sources.

From the project root on Apple silicon, with Blood and Zig on PATH, run the following to build the shared ARM64 library. This checks, tests and lints it before linking.

```sh
sh native/build.sh
```

For the window executable and ATK bridge use an ARM64 Debian 13 development environment. Install the development packages in [linux-dev-packages](linux-dev-packages). Unpack the official Linux compiler to /opt/blood. For [wgpu-native v29.0.1.1](https://github.com/gfx-rs/wgpu-native/releases/tag/v29.0.1.1), install the archive's include and lib trees under /usr/local and run ldconfig. The guest ships the runtime library and [notices](../guest/native/licenses/).

| Archive | SHA-256 |
| --- | --- |
| blood-0.0.27-linux-arm64.tar.gz | `ad4bcbe4fe12e65ca046b0d20f3ee0da6071c7149c9a466cf1626da9133971a8` |
| wgpu-linux-aarch64-release.zip | `015fcdf1dbae82e614a783cc38017e5399ae0927a889fe9b69c9b664bc61b47a` |

```sh
export BLOOD=/opt/blood/blood
sh surface/build.sh
```

Use `sh surface/build.sh --offline` with a populated Blood package cache. This was the tested build path. Copy both guest/native/cove and guest/native/cove-gallery back to the Mac project if working on a second machine. Rebuild the ISO in a fresh output directory with `./build.sh dist` and run `python3 tests/verify.py dist`.

[Verification](../tests/README.md) has instructions for exercising the live windows and panels. [Utilities](../utilities/README.md) covers the separate shell WebAssembly module.
