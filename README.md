# Cove Live 0.17 for Apple silicon

[Desktop tour](https://nipunbatra.github.io/cove-live/) · [Changelog](CHANGELOG.md) · [Desktop audit](docs/AUDIT.md) · [Verification](tests/README.md) · [Kula and Tantu UI](TANTU.md) · [Cove UI](surface/blood-ui/) · [Architecture](surface/README.md)

Cove Live boots Debian ARM64 into a native Blood desktop. Keep folders across sessions, inspect documents in Files, search by name or content and drag windows between four desks. Try the shared controls in Cove UI Gallery. Firefox, LibreOffice and Thunderbird run alongside native Blood apps. Openbox manages window placement. The classic Firefox-hosted workspace remains available from the Cove menu.

![A group of three files in the Projects tab and the group inspector](docs/images/selection.png)

## Download Cove Live 0.17

[Mac launcher ZIP](https://github.com/nipunbatra/cove-live/releases/download/v0.17.0/Cove-VM-0.17.zip) · [ARM64 ISO, 1.09 GB](https://github.com/nipunbatra/cove-live/releases/download/v0.17.0/Cove-Live-arm64.iso) · [SHA-256 checksums](https://github.com/nipunbatra/cove-live/releases/download/v0.17.0/SHA256SUMS) · [All release files](https://github.com/nipunbatra/cove-live/releases/tag/v0.17.0)

Download **both** the ISO and the launcher for Apple silicon. The launcher ZIP contains the Mac app and a blank disk seed. Keep the ISO filename unchanged. The GitHub source archives contain the build project. For the browser-based desktop, see [Cove OS](https://github.com/nipunbatra/cove-os).

To verify the two downloads before extraction, run `python3 tests/downloads.py ~/Downloads` from this repository. The script uses only the Python standard library.

## First boot

1. Extract **Cove-VM-0.17.zip**. Keep **Cove VM.app** alongside **Cove-Live-arm64.iso**.
2. Open **Cove VM.app** on an Apple silicon Mac with macOS 14 or later. The app has an ad hoc signature and no Apple notarization. If you prefer a local build, download [CoveData.tar.gz](https://github.com/nipunbatra/cove-live/releases/download/v0.17.0/CoveData.tar.gz) into the repository root and run `sh mac/build.sh` with Command Line Tools installed.
3. Let the default entry boot. Click in the guest, open Terminal and run `cove-status`. Check for **Persistent session** before doing work. The VM uses 4 GiB RAM, up to four virtual CPUs, NAT networking and a sparse 12 GiB disk.
4. Save your work, then choose **Cove VM → Shut Down Cove** on the Mac or **Cove → Power Off…** in Linux. Wait for the window to close. Run only one instance per data disk.

**Development image.** The guest signs in automatically as `cove` with passwordless sudo. Its disk is unencrypted and unattended updates are off. Keep sensitive files and accounts out of it. The ISO runs Linux applications. It has no macOS runtime.

## A first project

Open Files from the Dock. Select **readings.csv** and press Space to inspect the data. Escape closes Preview. A double-click opens the CSV in Calc. Double-click **totals.py** to open the same project in Text Editor. Choose **Run**, then enter `run` in Terminal. The example gives a net surplus of 1,150 Wh. You can also type `python3 totals.py` in a fresh Terminal. Try **daylight.py** for a Matplotlib plot.

![Python source and output on the Cove desktop](docs/images/workflow.png)

## New in 0.17

- **Find a command.** Press Ctrl+K in Files, Settings or Software. In Settings try “dark” or “contrast”. In Files try “open” or “new tab”. These are the first Cove windows to use [Kula and Tantu UI](TANTU.md).
- **Select several items.** Shift-click a range or Ctrl-click individual rows. Ctrl+A selects up to 50 items on the current page. The inspector shows a summary. Ctrl+O opens a searchable file picker.
- **Copy across windows.** Press Ctrl+C, open another Files window with Ctrl+Shift+N, choose a different folder and press Ctrl+V. Or press Ctrl+Shift+C in the original window to [choose a destination](docs/images/picker.png). Drop a file on a folder to review the copy. This supports regular files up to 128 MiB each.
- **Listen in Files.** Ctrl+Alt+O switches the guest’s Orca screen reader on or off. Use the arrow keys, Ctrl+F and F1 to hear file names, search and the shortcut guide. Only Files publishes this initial accessibility tree. Editable text and full control traversal still need work.
- **Change displays.** Normal Cove windows adjust to changed monitor boundaries. Six simulated removals and nine combinations of resolution and scale are covered by [the display checks](tests/README.md).

![The command palette in Cove Files](docs/images/commands.png)

## Everyday shortcuts

- **Search inside a project.** Press F9, type `text:solar` and use the arrow keys as matches arrive. A preview shows the file type and location. Return opens the file. Ctrl+Return reveals the containing folder.
- **Arrange a workspace.** Twelve Blood windows share traffic lights, a draggable title and a resize grip. Double-click the title to maximize or restore. F8 opens Overview. Choose a window with Up or Down and press Ctrl+Return to activate it. Change desks with Left or Right before Ctrl+Return to move it.
- **Edit and run.** Text Editor colors Python and Blood syntax. The caret line and high-contrast view stay plain. Ctrl+L focuses the filename. Escape returns to editing. Use Ctrl+S to save a copy under another name.
- **Hear a summary.** F7 or Ctrl+Shift+R reads a selection or status in each of the twelve windows. Repeat to stop speech. In Terminal the shortcut reads the heading. In Text Editor it reports the save state and caret position. Full screen-reader traversal remains open.

![A matching file and its location in F9 search](docs/images/search.png)

## Files and desktops

![Copying three Python files between tiled windows](docs/images/windows.png)

- **Pick up where you left off.** In Settings → Files, turn on Reopen tabs. Close Files and reopen it from the Dock. The last normally closed window saves up to six visible guest folders and their view and sort choices. Explicit folder launches leave the record alone. History, hidden folders, searches, Trash and the Mac share stay out of it. Turning this setting off removes the record.
- **Keep a search.** In Projects press Ctrl+F, enter `ext:py`, then press Ctrl+Shift+S. Choose the sidebar entry to rerun it, or use the shortcut again to remove it. Up to five queries and their guest folder names are stored in plain text. F9 uses a separate filename index under `~/.config/cove/names.db`. Disable Index filenames in Settings → Files to erase it and use live scans.
- **Inspect and listen.** In a wide Files window press Ctrl+Shift+P to toggle the inspector. Select a file and press F7 to hear its details. F1 opens the Files shortcut guide.
- **Arrange the desktop.** Drag a preview onto another desk in F8 Overview. In a Cove app, drag the title to move, double-click it to maximize or restore, and drag the bottom-right grip to resize. Choose Show Today in the Cove menu to enable the optional widget.

![Workspace Overview with six windows](docs/images/overview.png)

## Keyboard and navigation

1. **Files**. Open Projects, press Ctrl+T, then Ctrl+L and enter `~/Downloads`. Ctrl+Tab cycles forward and Ctrl+Shift+Tab cycles backward. Ctrl+Return opens a selected folder in a tab. Ctrl+W closes the current tab or the final window. Up to six tabs share a clipboard. Each keeps its own history, page, view, sort and query until you close the window. Use Ctrl+Left, Right or Up to go back, forward or up. Ctrl+1 selects icons and Ctrl+2 selects the list.
2. **Search**. Press F9 or Ctrl+Space. Try `text:solar`, `file:ext:csv`, `app:gallery`, `setting:contrast` or `event:review`. Select a result with the arrows and press Return. Right-click a file to open its containing folder. Global search indexes visible names in Home and skips symlinks. Content and complex queries use live scans. It checks up to 12,000 entries, collects up to 3,000 matches and displays up to 40 file hits. Text matching reads files up to 256 KiB. Search a shared Mac folder directly from Files.
3. **Workspaces**. Press F8 or click Desk in the menu bar. Click a preview to activate the window. Select a window, choose another desk and click Move Here. Left and Right inspect desks and Return opens the chosen desk. Ctrl+Alt+1 through 4 switches directly. Add Shift to send the focused window. The overview lists up to 32 windows, with snapshots for up to nine visible windows on the current desk and icons elsewhere.

![Cove Files with three tabs](docs/images/files.png)

## Everyday controls

| Action | How |
| --- | --- |
| Find an app | F9 or Ctrl+Space, type a name and press Return. Right-click to pin or unpin. |
| Plan a day | Click the clock, click a date in Today or press Ctrl+Alt+Y. Type an event and press Return. Click the entry to edit it or click × and confirm to delete. Ctrl+Left and Ctrl+Right change months. Ctrl+Up and Ctrl+Down change days. Ctrl+N focuses the event field. |
| Calculate | Press F9, type `23 * 5` and press Return. Ctrl+Alt+K opens Calculator. Use Ctrl+C to copy, Escape to clear and Ctrl+W to close. |
| Check resources | Ctrl+Alt+M. Click a column to sort, press Ctrl+F to search for a PID or process name, or pause the graphs. |
| Adjust sound and appearance | Click the sliders beside the clock. Appearance updates open Cove windows. Settings offers 100%, 110% and 120% interface sizes, increased contrast and reduced motion. Panels keep their own sizing. |
| Switch windows | Alt+Tab. Click a Dock icon to launch, raise or minimize. Right-click for window choices. |
| Use two apps | Ctrl+Alt+Left or Right tiles. Up toggles maximize. Down minimizes. Double-click a title bar to maximize or restore. |
| Open Files, Settings or Terminal | Ctrl+Alt+E, Ctrl+Alt+S or Ctrl+Alt+T. Terminal Here starts in the current folder. |
| Edit a document | Ctrl+Alt+D. Ctrl+S saves. Change the filename to save a copy. Ctrl+Z and Ctrl+Y undo and redo. |
| Read a file | Space in Files. Left and Right switch pictures or PDF pages. Zoom with Ctrl+= and Ctrl+−. Ctrl+0 fits the image. Shift+Left and Shift+Right pan a wide image. |
| Manage notifications | Click the bell or press Ctrl+Alt+N. Ctrl+D toggles quiet mode to pause banners. History retains up to 40 items on the guest disk. |
| Use the system menu | Ctrl+Alt+Space opens Openbox tools even if the Blood panels are unavailable. |
| Open classic Cove | Choose Classic Workspace from the top-left menu, or run `cove-workspace`. |

On a Mac keyboard, use **Option** for Alt. Some shortcuts may be reserved by the host. The menu and Dock offer mouse alternatives.

Terminal runs Bash in a Linux pseudo-terminal with scrollback. Ctrl+Shift+C copies the visible screen and Ctrl+Shift+V pastes. This version renders terminal text in a simple palette. Use `xterm` for applications that require full color or advanced terminal behavior. Text Editor handles UTF-8 files up to 60,000 bytes and saves a recovery copy under Projects when closing a modified document. Run is available for unchanged or saved Python files under Projects. Preview displays bounded image and PDF renders and a text excerpt. Use Document Viewer for advanced PDF controls.


Calendar keeps up to 120 single-line entries per day in `~/.config/cove/calendar.db`. Prefix an entry with a 24-hour time to sort it by time. Events use local dates with no reminders or calendar sync. Use a persistent disk to keep entries across restarts. Calculator uses immediate execution with up to eight fractional digits. F9 accepts two unsigned numbers and a single basic operator. Activity Monitor reads guest counters and shows CPU as a share of the whole VM.

## Install software

Firefox ESR is the external browser. Thunderbird, LibreOffice Writer, Calc, Impress and Draw, Geany, Mousepad, Document Viewer, Ristretto, mpv, Xarchiver, Galculator, Volume Control, Task Manager and Linux Files ship with the ISO. See the [package inventory](packages.tsv).

From **Cove Software**, choose **Get**, download the index on first use and review the package list. Choose **Install** to apply it to the guest. Check the status bar for completion and avoid shutdown during an install. For search across Debian, select **Debian packages**, refresh the index, then type a package name. For an alternative terminal workflow, open **Control + Alt + Space → Install a Package…** and enter a single Debian package name. For example, try `tree` or `htop`. APT requires internet access. Check dependencies before installing. For the official ARM64 [VS Code package](https://code.visualstudio.com/docs/setup/linux), choose **VS Code…** and review the Microsoft terms before continuing. The launcher checks the signed package index in a temporary directory. Package setup may offer a persistent update source. Microsoft binaries are not included. Run `cove-vscode --check` to check availability without installing.

These commands work offline in Linux Terminal.

```sh
cd ~/Projects
git --version
python3 --version
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python -c 'import numpy, matplotlib; print(numpy.__version__, matplotlib.__version__)'
```

Use `python -m pip install` in the activated environment for extra libraries. Packages need ARM64 support or a working build toolchain. The kernel still boots from the read-only ISO. APT alone cannot update that kernel. Avoid a distribution upgrade on the live overlay.

## Bring in Mac files

**No host folder is shared at startup.** In the Mac app choose **Cove VM → Share Mac Folder Read-Only…**. Choose a folder containing only material the guest can read, including hidden files. In Cove use **Cove Files → Mac folder** or browse `/mnt/mac/Shared`. Copy files into `~/Projects` to edit them. **Stop Sharing** removes the mount's shared directory. It does not erase copies already made in the guest. Sharing lasts only for the current VM session. The implementation uses [Apple shared directories](https://developer.apple.com/documentation/virtualization/shared-directories).

## Storage, backups and other VMs

The launcher uses [Apple Virtualization](https://developer.apple.com/documentation/virtualization/running-linux-in-a-virtual-machine) and creates `~/Library/Application Support/Cove Live 0.17/CoveData.raw`. All 0.17 launchers for this Mac user share that path. Run one at a time. Earlier versions, including 0.14, keep their own disks. No migration runs. Use **Show Virtual Disk** and back up the directory while fully shut down.

[Debian persistence](https://manpages.debian.org/trixie/live-boot-doc/persistence.conf.5.en.html) stores changes on top of the ISO. **Temporary session** ignores that disk. Without a matching data disk, changes disappear at shutdown. Download the blank disk templates from [Releases](https://github.com/nipunbatra/cove-live/releases/tag/v0.17.0).

Use an ARM64 Linux UEFI VM with 4 GiB RAM and 2–4 CPUs. Attach the ISO first as optical media and leave it connected. The persistence templates have a filesystem but no bootloader. Give each VM a separate writable copy. Do not attach personal drives.

| VM | Configuration |
| --- | --- |
| Cove VM | Tested on Apple silicon with read-only ISO and a raw data disk |
| QEMU | Tested as an [offline virtual CD](images/optical.png) using [this command](tests/optical.sh) |
| [UTM](https://docs.getutm.app/settings-qemu/settings-qemu/) | Suggested QEMU ARM64, UEFI, VirtIO display and network, and a copy of CoveData.qcow2. Untested. |
| [VirtualBox](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Introduction.html) | Requires support for ARM64 Linux and EFI. Attach a copy of CoveData.vdi. Untested. |

## Build and extend

[Kula and Tantu UI](TANTU.md) · [Cove UI](surface/blood-ui/) and the [desktop sources](surface/src/) implement the native windows, layouts, keyboard controls, text buffer, undo and redo, and image rendering. [Guest adapters](guest/native/) provide the PTY and terminal emulation, filesystem, desktop entry lookup, PDF decoding, notification service and window operations. A small C bridge connects each window to a private local socket. Picom composites the windows. The Mac VM launcher uses Swift. The [classic workspace](source/) retains its HTML interface and separate [Blood WebAssembly utilities](utilities/README.md).

The repository includes the compiled Linux runtime under `guest/native` and the classic WebAssembly utilities. To rebuild them, follow the [native build instructions](surface/README.md). Use `sh utilities/build.sh` for the classic WebAssembly library. Build the VM and a new ISO on Apple silicon with Docker, the macOS SDK and Command Line Tools.

```sh
./build.sh dist
python3 tests/verify.py dist
```

The build uses disposable containers. Debian packages can change between builds. Keep the ISO and data disk separate. Review redistribution terms before publishing the image.

## Website

GitHub Pages serves [docs/](docs/) from the main branch. To preview the site locally, run `python3 -m http.server 8040 --bind 127.0.0.1 --directory docs` in the repository and visit [localhost](http://127.0.0.1:8040/). The screenshot gallery works offline. Run `sh build/screenshots.sh` with `cwebp` installed to regenerate the lightweight gallery and thumbnails after replacing the original PNG captures. Download links point to versioned GitHub release assets.

## Credits and source

Cove Live is independent of Debian, Apple and elementary. [Cove OS](https://github.com/nipunbatra/cove-os) supplies the classic workspace. See the [photo and software credits](source/mac/CREDITS.md), [native library notices](guest/native/licenses/), [MicroPython license](source/mac/MicroPython.txt), [editor notices](source/mac/Editor.txt) and [PDF.js license](source/mac/PDFjs-LICENSE.txt). The [package inventory](packages.tsv) records each Debian binary package and version. Package copyrights are in /usr/share/doc inside the guest.
The [Debian source index](debian-sources.tsv) maps all 838 installed packages to the 556 source package versions recorded by dpkg in the released ISO. Each row includes the corresponding Debian Snapshot path. The ARM64 kernel sources are in [linux 6.12.123-1](https://snapshot.debian.org/package/linux/6.12.123-1/). The image builder separately uses [grub2 2.12-9+deb13u4](https://snapshot.debian.org/package/grub2/2.12-9%2Bdeb13u4/) for the EFI bootloader. See [the packing script](build/pack.sh) for the boot configuration. Archive availability depends on Debian.

To inspect the original package metadata from inside the guest, run the following.

```sh
dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\n'
```
