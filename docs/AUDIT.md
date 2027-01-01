# Cove Live desktop audit · 0.11

1 January 2027 · Apple silicon VM at 1440 × 900, Debian ARM64, Blood UI 0.0.27

Open Files and select readings.csv. Its inspector shows details and Quick Look. Try Ctrl+Shift+R to hear the selection, then F8 to move the window onto another desk. These everyday interactions drove the work on window controls, search and navigation.

This is a workflow comparison. The Cove findings come from the running VM, code inspection and the [tests](../tests/README.md). The reference columns draw on published product guides. There was no side-by-side speed benchmark or accessibility certification.

| Workflow | Reference behavior | Cove Live 0.11 | Remaining gap |
| --- | --- | --- | --- |
| Start work | [elementary OS](https://elementary.io/docs/learning-the-basics) offers an applications grid, search and arithmetic. [Spotlight](https://support.apple.com/guide/mac-help/search-with-spotlight-mchlp1008/mac) searches across content. | F9 searches apps, settings, calendar events, guest filenames and small text files. Arithmetic opens Calculator. Results can open a folder or a matching settings page. | Simple filename and extension queries use an optional local index. Text matching still scans files up to 256 KiB. No document extraction or cross-app action catalog. Hidden files, symlinks and Mac shares are excluded. |
| Switch tasks | The [Mac Dock](https://support.apple.com/guide/mac-help/use-the-dock-mh35859/mac) and elementary Dock surface apps and windows. The [Spaces guide](https://support.apple.com/guide/mac-help/work-in-multiple-spaces-mh14112/mac) describes moving windows between desktops. | F8 shows four desktops and current-desk snapshots. Drag a thumbnail to a desk, use Move Here, or press Ctrl+Alt+Shift and the desk number. Menu bar and shortcuts expose the current desk. | Four fixed desks. The overview holds up to 32 windows and nine snapshots. Other desks use icons. Resize recovery covers five Cove windows. No per-monitor Spaces or persistent placement. |
| Check the day | The elementary panel clock opens a calendar. [Apple Calendar](https://support.apple.com/guide/calendar/welcome/mac) supports accounts and shared plans. | The menu clock and optional Today widget open Calendar. Select a date to create, edit or delete local entries. | Times are text. No background alerts, recurrence, timezone conversion or account sync. |
| Change settings | [Control Center](https://support.apple.com/guide/mac-help/use-control-center-mchl50f94f8f/mac) and elementary indicators give direct access to common settings. | The sliders icon opens sound, mute, Do Not Disturb, dark appearance and four app shortcuts. | Cove appearance and scale do not extend to all third-party apps. Network and display settings still need Linux tools. |
| Diagnose load | [Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) shows resource use and process controls. | Blood renders 36 samples, sorts processes and filters by name or PID. CPU uses all virtual cores as the denominator. | Read-only. No per-process I/O or termination. RSS includes shared pages and cannot be summed to estimate total RAM use. |
| Organize files | Both desktops combine a places sidebar, search and multiple views. The [elementary design guide](https://docs.elementary.io/hig/) emphasizes clear hierarchy and consistent controls. | The inspector, six tabs, opt-in session restore, five saved searches and clickable breadcrumbs share one Files window. | Only the last normally closed window restores. No cross-window file dragging, multi-selection or tags. |
| Finish a task | Native desktop apps share keyboard and accessibility conventions. | Files, Settings and Software share integrated window controls, double-click zoom and resize grips. Ctrl+Shift+R reads a selection or summary in five apps. | Panels keep their own size. Calendar, Monitor, Preview and Editor still use separate title bars. Full screen-reader access, keyboard traversal and high DPI need work. |

## Visual and keyboard checks

- [Files](images/native.png) places folder names, tabs and the selected file above the fold. The inspector disappears at narrow widths. The narrowest list also hides dates. Ctrl+I still opens Get Info.
- [Files and Settings at 120%](../images/tiles.png) initially overlapped by 220 pixels on a 1440-pixel guest. Lowering the minimum logical width and adapting the toolbar, sidebar and columns allowed both windows to tile. Some long sidebar labels and wallpaper names truncate. We have not checked every scale and locale combination.
- A test resize from 1440 × 900 to 1024 × 768 kept both toolbars reachable. There is no promise of side-by-side tiling below the combined minimum width. Applications outside the managed set rely on Openbox.
- Blood supplies labels, roles and status metadata. The current Linux backend lacks a complete accessibility bridge. The explicit speech shortcut provides an offline summary with eSpeak NG. It cannot replace a screen reader. We still need keyboard-only testing with assistive technology across dialogs and third-party windows.

## What we measured

On a four-core, 4 GiB Apple silicon VM, [search_timing.py](../tests/search_timing.py) built two temporary trees with 4,000 files apiece. One tree had four- or five-byte files. The mixed tree added 0, 512, 4,096, 32,768 or 131,072 bytes to each file in rotation. Every query returned one filename hit or twenty content hits, as expected.

| Query | Files | First call | Median of four repeats |
| --- | --- | ---: | ---: |
| `sample-2104` | Tiny | 66.36 ms | 0.39 ms |
| `sample-2104` | Mixed | 67.06 ms | 0.45 ms |
| `text:solar` | Tiny | 61.80 ms | 54.14 ms |
| `text:solar` | Mixed | 2,673.62 ms | 2,719.15 ms |

The first filename call builds the index. Later calls validate directory stamps, prefilter names and rank candidates. The mixed content scan took about 2.7 seconds each time because Cove reads and normalizes file bodies on demand. No document text is stored in the index. These are provider timings on freshly created files, so the OS could cache disk reads. The 130 ms typing delay, other providers, drawing and user input are excluded. The [navigation suite](../tests/navigation_test.py) checks the 12,000-entry limit.

## Desktop cost

A fresh 0.11 install starts the menu bar and Dock. Today is optional. After the interaction tests, we ran [panel_cost.py](../tests/panel_cost.py) twice on the idle desktop, first with Today and again after hiding it. Each run sampled CPU time over ten seconds and read memory once from Linux smaps_rollup.

| Renderers | Total proportional set size | Private memory | CPU as a share of one core |
| --- | ---: | ---: | ---: |
| Menu bar, Dock, Today | 301.6 MiB | 241.1 MiB | 0.1% |
| Menu bar and Dock | 244.9 MiB | 190.0 MiB | 0.2% |

Hiding Today released about 51 MiB of private memory across these processes in this run. The measurements exclude adapters, the compositor and other guest services. PSS distributes shared pages across processes. The CPU readings are close to the sampling resolution. We cannot conclude that idle CPU improved. The menu bar alone held nearly 120 MiB of private memory after use, which warrants profiling.

## Next milestones

1. **0.12 · Consistent windows** — Extend integrated toolbars to Editor, Preview and Calendar. Check every label at 120%, add text alternatives for truncated names and measure first paint on software rendering.
2. **0.13 · Keyboard and assistive technology** — Exercise focus traversal with Orca and test return of focus after modal dialogs. Add accessible names to remaining icon controls and verify reduced motion across toolkits.
3. **0.14 · Search and memory** — Deliver incremental content results, measure time to the first painted hit, and profile renderer allocation over a longer desktop session. Recheck latency as the number of directories grows.
