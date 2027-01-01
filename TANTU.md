# Kula and Tantu UI in Cove Live

Cove Live 0.17.0 ships the Blood toolkit first called Kula UI. The 0.5.0 snapshot has three local packages, `kula`, `kula.desktop` and `tantu`. Files uses them for selection, lists, pickers, sheets and commands. Settings and Software share the command palette. Cove UI still draws the common frame and sidebar. The renderer remains Blood UI with wgpu on Linux.

## Try it on Debian 13 ARM64

Boot the [release ISO](https://github.com/nipunbatra/cove-live/releases/tag/v0.17.0) and press Ctrl+Alt+E. From this checkout in a Cove desktop session you can also run `python3 guest/native/session.py files`. That command uses the current Linux user's **real home** and existing preferences. Use a disposable VM to try out file operations.

| In Files | Action |
| --- | --- |
| Ctrl+K | Find a command available in the current view |
| Ctrl+O | Find and open a local file |
| Ctrl+1 or Ctrl+2 | Switch between icons and list |
| Shift-click or Shift+↑/↓ | Extend the selection |
| Ctrl-click | Toggle an item |
| Ctrl+A | Select this page |
| Ctrl+Shift+C | Choose a destination for the selected files |
| Ctrl+Shift+N | Open another window at the current guest folder |
| Ctrl+C and Ctrl+V | Copy and paste across Files windows and tabs |
| Drag onto a folder | Review the destination before copying |
| Escape | Close a sheet or clear selection |

The picker accepts a substring of a name on the current page. Return enters or opens the first match. With an empty filter, Return confirms a pending copy. Use Ctrl+F in the main window for recursive search. File launch, Quick Look and Terminal use external programs supplied in the full Cove guest.

![Copying a selection into a second Files window](docs/images/windows.png)

## Components

- [Tantu](surface/kit/tantu/) supplies the palette, sheets, picker, down/up events, rows, sort controls and notices. [Kula](surface/kit/kula/selection.blood) handles bounded selection and drop coordinates. The three package directories come from the Tantu SDK. Replace them together when updating. The workspace resolves them locally via `kit/*`.
- [Files](surface/src/tantu.blood) maps service row IDs to a 50-item page and routes gestures to the existing Cove session. [The inspector](surface/src/inspector.blood) summarizes multiple selections. [Main](surface/src/main.blood) cancels pending actions on navigation and restores the group on sheet dismissal.
- [The service](guest/native/chooser.py) resolves selected IDs against directory entries and picker buttons against callbacks. The UI passes no destination pathname. Commands 124 through 127 handle group clipboard, destination chooser, item activation and Open respectively. [Files](guest/native/files.py) owns the actual operations.

Copies are limited to regular files up to 128 MiB each. The picker shows 32 directory entries per page, plus navigation, using the bounded Files scan. It skips links. The service checks file identity, destination identity, current size and existing names. It will not overwrite a file. Copies are sequential. A later I/O failure reports the completed count and leaves completed copies in place. There is no transaction, content snapshot, folder copy, cross-window drag or cross-page selection.

## Desktop integration

The [clipboard adapter](guest/native/file_clipboard.py) writes references with inode, length and modification time to a private per-login runtime directory. Without a private directory, references stay in one window. Linux desktop applications use their own clipboard. Files rejects stale entries.

Ctrl+K opens the same palette from Settings and Software. The [Blood adapter](surface/src/tantu.blood) collects navigation items and only offers commands valid in the current view. Try changing contrast or filtering Software categories.

Ctrl+Alt+O enables Orca. The [Blood snapshot](surface/src/access.blood) follows focus, hides background rows under a modal and omits typed drafts. The Linux [adapter](guest/native/access.py) passes changed snapshots over a private socket to [the ATK bridge](surface/access.c). Only the foreground Files window marks an item focused.

## Rebuild and verify

Follow the [surface setup](surface/README.md) for Blood 0.0.27, the pinned wgpu headers and libraries, and Clang 19. Make the wgpu include directory visible to the chosen compiler. Build in a disposable checkout because the script updates the bundled guest binaries. For the X11 test install Xvfb, xauth, xdotool, Openbox, the Python Xlib and GdkPixbuf bindings, librsvg, fonts and Mesa Vulkan support.

```sh
sh surface/build.sh --offline
python3 tests/tantu_files_test.py
sh tests/tantu_smoke.sh
```

The automated X11 run starts a separate display and temporary home. It uses keyboard input and actual mouse drags, checks the explicit confirmation step and compares file contents. The service tests each use a temporary folder. The existing navigation, polish and native tests expect this checkout's guest directory at `/opt/cove`. Use a separate Debian test environment for those.

See the [test report](tests/README.md) for the full results and the [desktop audit](docs/AUDIT.md) for the standalone virtual list comparison. The component packages include local adjustments for accent colors, a scale-independent sort indicator and keyboard labels on Linux. Preserve these differences during an SDK refresh.
