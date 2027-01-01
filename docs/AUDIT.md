# Cove Live desktop audit · 0.17

1 January 2027 · Apple silicon VM at 1440 × 900, Debian ARM64, Blood UI 0.0.27

Open Files and select readings.csv. Its inspector shows details and Quick Look. Try F7 to hear the selection, then F8 to move the window onto another desk. These everyday interactions drove the work on window controls, search and navigation.

This is a workflow comparison. The Cove findings come from the running VM, code inspection and the [tests](../tests/README.md). The reference columns draw on published product guides. There was no side-by-side speed benchmark or accessibility certification.

| Workflow | Reference behavior | Cove Live 0.17 | Remaining gap |
| --- | --- | --- | --- |
| Start work | [elementary OS](https://elementary.io/docs/learning-the-basics) offers an applications grid, search and arithmetic. [Spotlight](https://support.apple.com/guide/mac-help/search-with-spotlight-mchlp1008/mac) searches across content. | F9 searches apps, settings, calendar events, guest filenames and small text files. Arithmetic opens Calculator. Text matches appear during a scan. Ctrl+Return opens the folder containing a file. | Simple filename and extension queries use an optional local index. Text matching still scans files up to 256 KiB. No document extraction or cross-app action catalog. Hidden files, symlinks and Mac shares are excluded. |
| Switch tasks | The [Mac Dock](https://support.apple.com/guide/mac-help/use-the-dock-mh35859/mac) and elementary Dock surface apps and windows. The [Spaces guide](https://support.apple.com/guide/mac-help/work-in-multiple-spaces-mh14112/mac) describes moving windows between desktops. | F8 shows four desktops and current-desk snapshots. Drag a thumbnail to a desk, use Move Here, or press Ctrl+Alt+Shift and the desk number. Menu bar and shortcuts expose the current desk. | Four fixed desks. The overview holds up to 32 windows and nine snapshots. Other desks use icons. Resize recovery covers twelve Cove windows. No per-monitor Spaces or persistent placement. |
| Check the day | The elementary panel clock opens a calendar. [Apple Calendar](https://support.apple.com/guide/calendar/welcome/mac) supports accounts and shared plans. | The menu clock and optional Today widget open Calendar. Use Ctrl+Up or Ctrl+Down to choose a date and Ctrl+N to add a local event. | Times are text. No background alerts, recurrence, timezone conversion or account sync. |
| Change settings | [Control Center](https://support.apple.com/guide/mac-help/use-control-center-mchl50f94f8f/mac) and elementary indicators give direct access to common settings. | The sliders icon opens sound, mute, Do Not Disturb, dark appearance and four app shortcuts. | Cove appearance and scale do not extend to all third-party apps. Network and display settings still need Linux tools. |
| Diagnose load | [Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) shows resource use and process controls. | Blood renders 36 samples, sorts processes and filters by name or PID. CPU uses all virtual cores as the denominator. | Read-only. No per-process I/O or termination. RSS includes shared pages and cannot be summed to estimate total RAM use. |
| Organize files | Both desktops combine a places sidebar, search and multiple views. The [elementary design guide](https://docs.elementary.io/hig/) emphasizes clear hierarchy and consistent controls. | Files has six tabs, saved searches, a group inspector and cross-window copy. Ctrl+O and Ctrl+Shift+C open filtered sheets. | Only the last normally closed window restores. Cross-window drag, selection across pages, group renaming, directory copies and tags remain open. |
| Finish a task | Native desktop apps share keyboard and accessibility conventions. | Twelve windows share integrated title controls, double-click zoom and resize grips. F7 reads a selection or summary. Ctrl+K finds commands across Files, Settings and Software. The editor and terminal tile side by side. | Panels keep their own size. The component Gallery and third-party applications still use independent title bars. Full screen-reader access, keyboard traversal and high DPI need work. |

## Visual and keyboard checks

- [Files](images/native.png) places folder names, tabs and the selected file above the fold. The inspector disappears at narrow widths. The narrowest list also hides dates. Ctrl+I still opens Get Info.
- [Files and Settings at 120%](../images/tiles.png) initially overlapped by 220 pixels on a 1440-pixel guest. Lowering the minimum logical width and adapting the toolbar, sidebar and columns allowed both windows to tile. Compact sidebars use shorter labels, and wallpaper previews keep accessible names when captions disappear. Long filenames and tab names can still truncate. We have not checked every scale and locale combination.
- A test resize from 1440 × 900 to 1024 × 768 kept both toolbars reachable. There is no promise of side-by-side tiling below the combined minimum width. Applications outside the managed set rely on Openbox.
- In [Files](images/selection.png), Ctrl+Alt+O starts Orca. An [AT-SPI client and Orca](../tests/accessibility.sh) followed selection, search, the F1 sheet, folder creation and [Commands](images/commands.png). Escape returned from the shortcut guide to search. The command palette returned focus to the selected item. Screen reader navigation remains partial. The bridge has no AT-SPI Text or Action implementation and covers only Files.
- After reboot the Mac VM restored three tabs and the Downloads icon view. At 120% the [two tiled Files windows](images/windows.png) copied the three Python search results to Downloads. All destination files matched their sources byte for byte.
- The [scale matrix](../tests/multitask.sh) exercised all nine combinations of 100%, 110% and 120% with 1024 × 768, 1280 × 800 and 1440 × 900. [Display recovery](../tests/displays.sh) survived six virtual monitor removals with an unchanged root size. The test used a borderless client and two logical displays. A separate headless Blood suite exercises long translated labels, Unicode filenames, high contrast and compact layouts. These are rendering and state checks. Physical displays, per-monitor scaling and full interface translation still need testing.
- The [application workflow](../tests/apps.sh) opens Files help in the middle of a search and verifies that the rest of the query can be typed after Escape. Calendar date navigation and editing, Monitor double-click zoom and Text Editor filename focus use the same desktop test.
- The Dock omits spring magnification when Reduce motion is on. The setting applies to the native Cove UI. Third-party application animations remain independent.

## Search and first paint

[Search timing](../tests/search_timing.py) creates 4,000 files in an isolated guest home. Each file contains `wind` or `solar`. Mixed files add 0, 512, 4,096, 32,768 or 131,072 ASCII bytes in rotation. The nested variant uses 200 directories of 20 files each. The test checks for one filename match and twenty text hits every time.

| Query | Layout | First call | Median of four repeats |
| --- | --- | ---: | ---: |
| `sample-2104` | Tiny | 61.16 ms | 0.45 ms |
| `sample-2104` | Mixed | 64.13 ms | 0.46 ms |
| `sample-2104` | Mixed, nested | 79.18 ms | 2.96 ms |
| `text:solar` | Tiny | 46.54 ms | 47.39 ms |
| `text:solar` | Mixed | 101.00 ms | 100.64 ms |
| `text:solar` | Mixed, nested | 104.76 ms | 102.38 ms |

The first name query builds the index. Subsequent calls check directory timestamps and rank matches. Content search still reads file bodies. On the flat mixed set the provider emitted the first match after 5.57 ms on the initial pass.

The [pixel probe](../tests/paint_timing.py) replaces the last character in an unsuccessful search with the final letter in `text:solar` and waits for the blue source file icon. The five measurements were 170.9, 165.9, 173.0, 174.1 and 181.5 ms, with a median of 173.0 ms. These include the input delay and the time to paint.

The first red and green controls appeared after 547.1 ms in Files, 520.3 ms in Text Editor, 520.8 ms in Calendar and 517.9 ms in Applications. These single launches on a four-core, 4 GiB VM measure time to the first toolbar, which can precede a usable document.

## Persistent panels

[panel_cost.py](../tests/panel_cost.py) reads Linux smaps_rollup after ten seconds of idle CPU sampling. PSS apportions shared pages among processes. These totals cover just the panel renderers. They exclude the Python adapters, compositor, other Linux services and Mac host.

| Session | Panels | PSS | Private memory | CPU share of one core |
| --- | --- | ---: | ---: | ---: |
| Fresh | Bar and Dock | 181.0 MiB | 124.5 MiB | 0.1% |
| Fresh | Bar, Dock and Today | 246.1 MiB | 184.0 MiB | 0.1% |
| After the tour and app tests | Bar and Dock | 266.5 MiB | 211.6 MiB | 0.1% |
| After the tour and app tests | Bar, Dock and Today | 331.3 MiB | 270.6 MiB | 0.1% |

The menu bar and Dock together retained 87.1 MiB more private memory after the tour and app tests than on a fresh desktop. The idle CPU sample was low in both cases. The increase after interaction merits separate investigation.

### One hour at idle

The [idle monitor](../tests/panel_session.py) sampled the bar, Dock and Today once a minute for an hour. All three retained the same process IDs across [61 samples](../tests/results/panels-0.17.csv). Their combined private memory rose from 148.01 to 148.58 MiB, peaking at 148.85 MiB. Mean CPU use was 0.141% of one core. PSS ranged from 192.98 to 218.88 MiB as the renderer processes shared memory with other clients.

This separate test ran on an ARM64 Linux builder at 1440 × 900 in Xvfb with a pre-release 0.17 build. No apps opened in that display during the test. The small idle change does not explain the higher memory retained after interaction in the Mac VM. A repeated workflow test should track how much memory returns after closing apps.

## Tantu and Kula in Files

The [three local packages](../surface/kit/) now supply selection, collection layout, sort headers, pickers and commands. The release keeps Files pagination. It formats at most 50 rows per page, skips repeated sorting of unchanged snapshots and transfers a selection by ID. The [destination sheet](images/picker.png) checks targets through the guest service.

### What the list costs

[The timing script](../tests/list_timing.py) opens a 982 × 584 Files window on 3,000 zero-byte text files. It passes the same 3,000 sorted filenames to a [standalone Blood program](../surface/listlab/main.blood) using Kula’s virtual collection. Both ran on the same ARM64 Linux builder under Xvfb, with the same software renderer. Each row reports one launch, 20 alternating arrow keys and 20 wheel events. The probe measures time to changed client pixels, including input dispatch and polling.

| Program | Window mapped | Median arrow | Median wheel | PSS |
| --- | ---: | ---: | ---: | ---: |
| Files | 127.8 ms | 36.2 ms | 35.3 ms | 109.0 MiB |
| Kula list | 78.4 ms | 12.4 ms | 22.3 ms | 75.9 MiB |

Mapping can precede first paint. The probe omits metadata, filesystem scanning, tabs, icons, the inspector and the Files service process. Files PSS includes that process. These samples justify trying the collection with a full Files row. They cannot predict the speed or memory savings of such a change.

## Next milestones

1. **0.18 · Accessible controls.** Extend the bridge to Settings and Software, implement editable text and actions, and check focus after closing every sheet.
2. **0.19 · Large directories.** Render full Files rows through a virtual collection and repeat the same input test. Add progress, cancellation and undo for batch copies before removing the page boundary.
3. **0.20 · Displays and resource use.** Test physical monitor changes, independently scaled panels and translated titles. Measure resident memory after repeated use as well as at idle.
