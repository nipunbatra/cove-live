# Cove Live

## 0.17.0 · 1 January 2027

[Desktop tour](https://nipunbatra.github.io/cove-live/) · [Kula and Tantu UI](TANTU.md) · [Desktop audit](docs/AUDIT.md) · [Verification](tests/README.md)

This ARM64 release combines 0.15, 0.16 and 0.17. The new Mac launcher creates a separate 12 GiB data disk. Back up earlier disks before switching versions. Previous files stay on those disks until you copy them over.

### 0.15 · Kula and keyboard access

- Integrated the three Blood packages from Tantu UI 0.5, including Kula selection and desktop components. Files, Settings and Software now open a searchable command palette with Ctrl+K. Its actions follow the current view and selection.
- Added the Files screen reader setting and Ctrl+Alt+O. Orca can follow the focused file, search field, command and dialog through an opt-in AT-SPI bridge. Closing the screen reader releases its process. F7 summaries remain available separately.
- Kept draft text and document contents out of the new accessibility channel. It currently reports roles, names, focus and selection in Files. Other native windows and full editable text access remain work in progress.

### 0.16 · Working with several files

- Shift-click or use Shift with the arrow keys to select a range. Ctrl-click toggles individual files. Ctrl+A selects the current page. The inspector shows the group and offers copy actions.
- Open the file picker with Ctrl+O. Press Ctrl+Shift+C to choose a destination or drop the selection on a folder and review the copy. Favorite locations include Projects, Downloads, Documents and Pictures when available.
- Ctrl+Shift+N opens a second Files window. Copy and paste regular files across windows and tabs with Ctrl+C and Ctrl+V. The private login clipboard stores references and checks for modified or replaced files before pasting. Existing destinations are never replaced.

### 0.17 · Window behavior and responsive lists

- Files formats only the displayed page and reuses sorted entries while the folder snapshot and sort settings stay unchanged. A [standalone Kula list](surface/listlab/) makes the rendering costs measurable.
- File selections and the command palette follow the accent color. Sort directions retain their shape with Linux fonts. Tab, list and icon views keep the Files shortcuts.
- Window recovery now checks RandR display layout changes even when the desktop size stays constant. Releasing a moved window on a second monitor keeps the title and resize grip within its work area.
- Added 196 automated cases over 0.14, taking the suite to 650. Separate checks cover real Orca announcements, copy and drag gestures, three scales at three resolutions, simulated monitor changes, boot and persistence. The website now shows 20 captures from the VM.

## 0.14.0 · 1 January 2027

[Desktop tour](https://nipunbatra.github.io/cove-live/) · [Blood UI](surface/blood-ui/) · [Desktop audit](docs/AUDIT.md) · [Verification](tests/README.md)

This ARM64 image combines the 0.12, 0.13 and 0.14 milestones. The 0.14 Mac launcher creates a separate disk. It leaves existing data disks in place. Files do not migrate automatically.

### 0.12 · A shared window design

- Twelve Blood windows share traffic lights, draggable titles, double-click maximize and restore, and a resize grip. Calendar, Calculator, Notifications, Preview, Terminal, Text Editor and Activity Monitor now draw their own controls alongside Files, Settings, Software, Overview and Applications.
- Added reusable labeled commands, captions, dividers, hover and pressed states to Cove UI. Compact sidebars use shorter labels and keep the full names in accessibility metadata.
- Added Estuary, an original illustrated wallpaper. The Dock animates icon size with a spring and honors Reduce motion. Previous desktop pictures remain available.
- Text Editor highlights visible Python and Blood source lines. High contrast and the line being edited use plain text.

### 0.13 · Keyboard and speech

- F7 and Ctrl+Shift+R speak the current selection or a short status summary through eSpeak NG. Terminal input and document text stay out of these summaries. Full Linux screen-reader traversal remains open.
- In Overview use Up and Down to select a window and Ctrl+Return to activate it. Select a different desk before Ctrl+Return to move the window.
- Ctrl+N focuses the Calendar entry field. Ctrl+Up and Ctrl+Down step through days. Ctrl+L selects the editor filename field, Ctrl+F finds a process and Ctrl+0 fits Preview to its window.
- Files restores keyboard focus when a sheet opened from search closes. The new app tests continue typing after dismissing the shortcut guide.

### 0.14 · Search and renderer costs

- Try F9 and `text:solar`. File matches appear during a scan. New hits append without disturbing the selected target. A wide window shows its location and actions. Ctrl+Return opens the containing folder.
- The scanner takes a fast path for ASCII and retains accent folding for Unicode. A replacement query cancels the previous worker. Search still skips hidden files and symlinks, and text scans stop at 256 KiB per file.
- Each Blood client requests only the artwork used by its view. Persistent panels start with smaller scenes and return unused heap pages after a burst of activity. Added client-pixel timing and search callback measurements.
- Added 83 automated tests, bringing the total to 454. Also exercised nine real-desktop workflows, a persistent Apple silicon VM, a diskless QEMU boot and 15 website screenshots at four viewport widths.

## 0.11.0 · 1 January 2027

[Desktop tour](https://nipunbatra.github.io/cove-live/) · [Blood UI components](surface/blood-ui/) · [Desktop comparison](docs/AUDIT.md) · [Test report](tests/README.md)

This ARM64 release combines three milestones. The Mac launcher starts a separate virtual disk for 0.11. Keep your earlier disk and launcher if you need files from a previous version.

### 0.11 · Windows and the desktop

- Drag a window preview onto a desk in F8 Overview. The destination highlights as you move. Keyboard transfer and the click-to-move controls are still available.
- Double-click a blank toolbar area to maximize or restore Files, Settings and Software. Drag the toolbar to move the window or the lower-right grip to resize it. The desktop brings these windows, Applications and Overview back into view after the guest display shrinks.
- Tightened narrow layouts so Files and Settings fit side by side on the 1440 × 900 guest at 120% scale. Kept full compositor repaints after a partial repaint experiment left stale patches on overlapping windows.
- Added the illustrated Horizon wallpaper. The Dock and menu bar start on their own. Choose **Show Today** from the Cove menu to add the calendar widget. This saves one renderer on a fresh desktop.

### 0.10 · Files and search

- Open **Settings → Files → Reopen tabs** to restore up to six visible guest folders, the active tab, view and sort order. The last normally closed Files window supplies the session. Opening a specific folder leaves it alone.
- Save up to five searches with Ctrl+Shift+S. Select a saved query in the sidebar to run it in the original folder. Use the shortcut again to remove it.
- Global search now keeps a local index of visible guest filenames. It checks folder changes before reuse, then ranks candidates with Blood. Text searches still scan on demand. Turning off **Index filenames** deletes the cache.
- Added an inspector with a breakdown of the current page, file details and actions. Ctrl+Shift+P toggles it when the window is wide enough.

### 0.9 · Blood UI and accessibility

- Added shared window controls, segmented buttons and surface styles to Cove UI. Files, Settings and Software now integrate the toolbar into the window. Files gains new symbols, a quieter sidebar, prominent tabs and a compact list.
- Press F1 in Files for the shortcut guide. Press Ctrl+Shift+R in Files, Applications, Settings, Software or Overview for a spoken selection or summary. Repeat to stop. Speech uses the guest's offline eSpeak NG engine. Complete screen-reader navigation remains open.
- Added control descriptions, headings, switch and radio states, and status announcements in Blood. The Linux runtime still needs a complete accessibility bridge.

## 0.8.0 · 1 January 2027

[Desktop tour](https://nipunbatra.github.io/cove-live/) · [Cove UI](surface/blood-ui/) · [Audit](docs/AUDIT.md) · [Test report](tests/README.md)

The 0.6, 0.7 and 0.8 milestones ship together in one ARM64 image. On Apple silicon, the 0.8 launcher creates a separate data disk. Earlier disks stay in place. Files and installed packages do not migrate automatically.

### 0.8 · Cove UI

- Added a shared Blood package with its own manifest, tests, documentation and a standalone Gallery. Try `app:gallery` from F9. Rename a sample, change accents or compare light and dark controls without touching your settings.
- Applied the shared palette and control styles to the native desktop. Open Cove windows follow appearance changes. Settings adds stronger contrast, reduced motion and three interface sizes. The Dock respects reduced motion.
- Added the Tide wallpaper and new icons for workspace controls and the gallery. Replaced the website tour with 12 captures from the running desktop.
- Added 33 Blood tests and 44 navigation and service tests since 0.5, bringing the total to 293. Added a guest keyboard test and a repeatable search timing script.

### 0.7 · Four workspaces

- F8 and the menu bar’s Desk button open Workspace Overview. Choose a window to bring it forward. Select a window and choose another desk to move it there.
- Ctrl+Alt+1 through 4 switches desktops. Add Shift to send the focused window.
- The overview shows snapshots from the current desk and icons for other windows. It checks the window identity again before moving or activating it.

### 0.6 · Files and search

- Files now holds up to six tabs per window. Tabs keep separate navigation history, search, sorting and view settings. Copy and paste work across tabs.
- Use Ctrl+L to jump to a path, Ctrl+Return to open a selected folder in another tab, and Ctrl+Tab or Ctrl+Shift+Tab to cycle. Breadcrumbs, a visible sort direction and keyboard navigation complement the sidebar.
- F9 or Ctrl+Space searches apps, guest files, small text files, settings and calendar events. Try `text:solar` or `setting:contrast`. Right-click a file result to show its folder. A new query cancels the previous scan.

## 0.5 · 1 January 2027

[Tour the desktop](https://nipunbatra.github.io/cove-live/) · [Desktop audit](docs/AUDIT.md) · [Verification](tests/README.md)

- **Calendar** shares its Blood month grid with Today. Pick any date, save a local event, edit its title or confirm deletion. The menu-bar clock opens the full month.
- **Calculator** supports the keyboard, copy, percentages and immediate arithmetic. Type `23 * 5` in Applications and press Return to continue with the result.
- **Activity Monitor** plots CPU and memory, filters by name or PID, and sorts by CPU, resident memory, thread count and PID. Pause freezes the readings.
- **Control Center** puts sound, mute, Do Not Disturb, dark appearance and app shortcuts behind the sliders beside the clock.
- **Desktop** opens on the Pacific wallpaper with a translucent menu bar and Dock, a separate Trash section, a calendar icon that follows the guest date, compact buttons and quieter Files selection colors. Galculator keeps its Linux name.
- **Verification** adds 40 Blood checks, 26 adapter tests and a guest smoke script for the three new windows. The website gallery uses screenshots from the running ISO.
- **Storage** uses a separate 0.5 disk. Keep the previous VM to access older work. There is no automatic migration.

## 0.4 · 31 December 2026

[Desktop tour](https://nipunbatra.github.io/cove-live/) · [Release guide](README.md) · [Test report](tests/README.md)

- **Native desktop.** The guest now starts a Blood menu bar, Dock and Today widget. The menu bar follows the active app and offers file, folder, sound, window and power controls. The Dock shows running apps, switches windows and follows the size, magnification and auto-hide preferences in Settings.
- **Applications.** F9 or Ctrl+Space searches the installed Linux desktop entries. Return launches the first match. Right-click to pin or remove an app. Favorites survive a persistent reboot.
- **Notifications.** Desktop apps can send banners through the session D-Bus service. The bell opens the most recent 40 entries with individual dismissal, Clear All and Do Not Disturb.
- **Terminal.** A Blood window connects to Bash through a Linux pseudo-terminal. It supports interactive Python, scrollback, resize, command history, Ctrl+C, clipboard shortcuts and Terminal Here in Files.
- **Text Editor.** Open UTF-8 documents from Files. Edit with selection, line numbers, keyboard shortcuts and undo or redo. Save a copy under another name, detect changes made by another app and recover unsaved text on close. Launch saved Projects Python scripts in Terminal with an explicit confirmation.
- **Preview.** Press Space in Files to inspect an image, PDF or text excerpt. Step between images or PDF pages, zoom and pan. Double-click a CSV to use Calc.
- **Compatibility.** Linux applications and Classic Workspace remain available. The Mac launcher creates a separate 0.4 disk. Previous releases and their data stay in place.
- **Verification.** Added 26 Blood UI tests, 36 Linux service tests, live window automation and responsive website checks. The release includes a local screenshot tour and a separate Mac launcher download.

## 0.3 · 31 December 2026

- Added three native Blood applications. Open them from the Dock, Applications, the Linux menu or a terminal. Existing web tools remain in the Dock context menus.
- **Cove Files** adds recursive Bloodfin search, list and icon views, Quick Look, new files and folders, rename, duplicate, single-file copy, restorable Trash, a read-only Mac location, Terminal Here and Studio integration.
- **Cove Settings** adds six searchable panels covering appearance, desktop and Dock, Files defaults, sound, storage and system information. Settings persist on the guest disk and update the desktop.
- **Cove Software** adds curated apps, installed launchers, Debian package search, first-use index setup, dependency previews and an explicit install action.
- **CoveKit** shares the Blood window, navigation, styling, controls and view definitions across all three apps. Added rounded windows, shadows, left-side controls, light and dark title bars, centered launch and Dock window matching.
- Kept the existing Debian desktop, applications and read-only Mac folder sharing. The 0.3 launcher creates a separate blank data disk. Earlier data stays on the old disks.
- Added renderer, package, file, preference, Dock and guest window tests. See [verification](tests/README.md) and [build notes](surface/README.md).

## 0.2 · 31 December 2026

- **Applications** discovers Linux desktop apps, loads their own icons and supports category browsing, search, Dock favorites and window switching. The desktop starts here on first boot. Use the Linux menu from any Cove app.
- **Activity Monitor** shows real Linux processor and memory usage, a two-minute graph and sortable, filterable resident processes. Pause a sample to read it.
- **Blood utilities** implement search scoring, Dock decisions, CPU and memory math, rolling history and process ranking. The same WebAssembly module runs in the offline desktop and in the browser tests.
- **Daily apps** include Firefox ESR in a separate browsing profile, Thunderbird, LibreOffice Writer, Calc, Draw and Impress, Geany, Mousepad, Evince, Ristretto, mpv, PCManFM, Xarchiver, a calculator, system volume and task management. Installed system desktop entries appear in Applications. VS Code is an optional Microsoft download.
- **Projects** brings one Linux directory into Cove Files and Studio. Preview files, copy text between Cove and Linux, open files with a compatible desktop application, start Bash in a project folder and run saved Python scripts with confirmation. Studio detects external edits and offers to save a copy.
- **Native windows** have an Openbox theme with left-side controls. Zoom keeps the menu and Dock visible. Control + Option + arrow keys tile, zoom and minimize. The Linux menu and Dock bring back native windows.
- **Mac folder sharing** grants the running guest read-only access to one selected folder. Sharing starts off. The Mac launcher uses a separate data directory for 0.2.
- Added native Blood tests, file and portal tests, a desktop integration suite and additional guest checks. See [verification](tests/README.md).

## 0.1

First Apple silicon development image with a Debian live system, the Cove 1.6 desktop, a Swift VM launcher, optional persistent virtual disks, a GTK launcher and Linux developer tools.
