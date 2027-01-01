# Cove Live desktop audit · 0.8

1 January 2027 · Apple silicon VM at 1440 × 900, Debian ARM64, Blood UI 0.0.27

Start with F9 and type `text:solar`. Select readings.csv to open it in LibreOffice Calc, or right-click it to return to Projects. Open a second tab, then press F8 to decide which desk should hold the work. This crosses four boundaries that were separate in 0.5 — search, Files, a Linux application and the window manager.

This is a workflow comparison. The Cove findings come from the running VM, code inspection and the [tests](../tests/README.md). The reference columns draw on published product guides. There was no side-by-side speed benchmark or accessibility certification.

| Workflow | Reference behavior | Cove Live 0.8 | Remaining gap |
| --- | --- | --- | --- |
| Start work | [elementary OS](https://elementary.io/docs/learning-the-basics) offers an applications grid, search and arithmetic. [Spotlight](https://support.apple.com/guide/mac-help/search-with-spotlight-mchlp1008/mac) searches across content. | F9 searches apps, settings, calendar events, guest filenames and small text files. Arithmetic opens Calculator. Results can open a folder or a matching settings page. | The guest scans Home on demand. No persistent index, action catalog or document extraction. Hidden files, symlinks and Mac shares are excluded. |
| Switch tasks | The [Mac Dock](https://support.apple.com/guide/mac-help/use-the-dock-mh35859/mac) and elementary Dock surface apps and windows. elementary also offers a multitasking view. | F8 shows four desktops and current-desk snapshots. Move Here sends a selected window. Menu bar and shortcuts expose the current desk. | Four fixed desks. The overview holds up to 32 windows and nine snapshots. Other desks use icons. No drag between desks or display-aware restore. |
| Check the day | The elementary panel clock opens a calendar. [Apple Calendar](https://support.apple.com/guide/calendar/welcome/mac) supports accounts and shared plans. | Menu clock and Today both open Calendar. Select a date to create, edit or delete local entries. | Times are text. No background alerts, recurrence, timezone conversion or account sync. |
| Change settings | [Control Center](https://support.apple.com/guide/mac-help/use-control-center-mchl50f94f8f/mac) and elementary indicators give direct access to common settings. | The sliders icon opens sound, mute, Do Not Disturb, dark appearance and four app shortcuts. | Cove appearance and scale do not extend to all third-party apps. Network and display settings still need Linux tools. |
| Diagnose load | [Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) shows resource use and process controls. | Blood renders 36 samples, sorts processes and filters by name or PID. CPU uses all virtual cores as the denominator. | Read-only. No per-process I/O or termination. RSS includes shared pages and cannot be summed to estimate total RAM use. |
| Organize files | Both desktops combine a places sidebar, search and multiple views. The [elementary design guide](https://docs.elementary.io/hig/) emphasizes clear hierarchy and consistent controls. | Six tabs, independent folder history and views, editable locations, clickable breadcrumbs, Space for Preview and a window clipboard. | Tabs close with the window. No cross-window drag and drop, tags or saved searches. |
| Finish a task | Native desktop apps share keyboard and accessibility conventions. | Cove UI supplies shared controls and colors. Native apps follow appearance changes. Interface sizes of 100%, 110% and 120%, contrast and reduced motion are available. | Panels keep their own size. Screen-reader output, high DPI and complete keyboard traversal remain unverified. |

## What we measured

On the four-core, 4 GiB Apple silicon VM, [search_timing.py](../tests/search_timing.py) created 4,000 tiny text files, then searched them five times per query. It checked one filename hit and twenty content hits on every pass.

| Query | Five warm-cache scans in ms | Median |
| --- | --- | ---: |
| `sample-2104` | 28, 27, 27, 27, 27 | 27 ms |
| `text:solar` | 52, 51, 50, 51, 51 | 51 ms |

This measures the file provider. The launcher waits 130 ms after typing before beginning the scan, then collects and paints results. Files near the text limit, cold disks and larger trees can take longer. The [navigation suite](../tests/navigation_test.py) checks that the provider reports a limit for a 12,001-entry tree.

After the interaction tests, a single process sample showed 154 MiB RSS for the menu bar, 152 MiB for the Dock and 204 MiB for Today. Shared mappings count in multiple processes. These figures justify profiling the software renderer and idle services before introducing more always-on panels.

## Next milestones

1. **0.9 · Keyboard and accessibility**. Test focus traversal and announcements with a screen reader. Check compact tiled layouts at 120% and test motion changes with a keyboard.
2. **0.10 · Files and search**. Add opt-in session restoration, saved searches and explicit indexing controls. Compare cold and warm searches on mixed-size documents, including time to the first usable result.
3. **0.11 · Window management**. Exercise changing display sizes and recovering off-screen windows. Test keyboard transfer across toolkits, then add dragging between desks and measure idle CPU and private memory.
