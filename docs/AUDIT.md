# Cove Live desktop audit · 0.14

1 January 2027 · Apple silicon VM at 1440 × 900, Debian ARM64, Blood UI 0.0.27

Open Files and select readings.csv. Its inspector shows details and Quick Look. Try F7 to hear the selection, then F8 to move the window onto another desk. These everyday interactions drove the work on window controls, search and navigation.

This is a workflow comparison. The Cove findings come from the running VM, code inspection and the [tests](../tests/README.md). The reference columns draw on published product guides. There was no side-by-side speed benchmark or accessibility certification.

| Workflow | Reference behavior | Cove Live 0.14 | Remaining gap |
| --- | --- | --- | --- |
| Start work | [elementary OS](https://elementary.io/docs/learning-the-basics) offers an applications grid, search and arithmetic. [Spotlight](https://support.apple.com/guide/mac-help/search-with-spotlight-mchlp1008/mac) searches across content. | F9 searches apps, settings, calendar events, guest filenames and small text files. Arithmetic opens Calculator. Text matches appear during a scan. Ctrl+Return opens the folder containing a file. | Simple filename and extension queries use an optional local index. Text matching still scans files up to 256 KiB. No document extraction or cross-app action catalog. Hidden files, symlinks and Mac shares are excluded. |
| Switch tasks | The [Mac Dock](https://support.apple.com/guide/mac-help/use-the-dock-mh35859/mac) and elementary Dock surface apps and windows. The [Spaces guide](https://support.apple.com/guide/mac-help/work-in-multiple-spaces-mh14112/mac) describes moving windows between desktops. | F8 shows four desktops and current-desk snapshots. Drag a thumbnail to a desk, use Move Here, or press Ctrl+Alt+Shift and the desk number. Menu bar and shortcuts expose the current desk. | Four fixed desks. The overview holds up to 32 windows and nine snapshots. Other desks use icons. Resize recovery covers twelve Cove windows. No per-monitor Spaces or persistent placement. |
| Check the day | The elementary panel clock opens a calendar. [Apple Calendar](https://support.apple.com/guide/calendar/welcome/mac) supports accounts and shared plans. | The menu clock and optional Today widget open Calendar. Use Ctrl+Up or Ctrl+Down to choose a date and Ctrl+N to add a local event. | Times are text. No background alerts, recurrence, timezone conversion or account sync. |
| Change settings | [Control Center](https://support.apple.com/guide/mac-help/use-control-center-mchl50f94f8f/mac) and elementary indicators give direct access to common settings. | The sliders icon opens sound, mute, Do Not Disturb, dark appearance and four app shortcuts. | Cove appearance and scale do not extend to all third-party apps. Network and display settings still need Linux tools. |
| Diagnose load | [Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) shows resource use and process controls. | Blood renders 36 samples, sorts processes and filters by name or PID. CPU uses all virtual cores as the denominator. | Read-only. No per-process I/O or termination. RSS includes shared pages and cannot be summed to estimate total RAM use. |
| Organize files | Both desktops combine a places sidebar, search and multiple views. The [elementary design guide](https://docs.elementary.io/hig/) emphasizes clear hierarchy and consistent controls. | The inspector, six tabs, opt-in session restore, five saved searches and clickable breadcrumbs share one Files window. | Only the last normally closed window restores. No cross-window file dragging, multi-selection or tags. |
| Finish a task | Native desktop apps share keyboard and accessibility conventions. | Twelve windows share integrated title controls, double-click zoom and resize grips. F7 reads a selection or summary. The editor and terminal tile side by side. | Panels keep their own size. The component Gallery and third-party applications still use independent title bars. Full screen-reader access, keyboard traversal and high DPI need work. |

## Visual and keyboard checks

- [Files](images/native.png) places folder names, tabs and the selected file above the fold. The inspector disappears at narrow widths. The narrowest list also hides dates. Ctrl+I still opens Get Info.
- [Files and Settings at 120%](../images/tiles.png) initially overlapped by 220 pixels on a 1440-pixel guest. Lowering the minimum logical width and adapting the toolbar, sidebar and columns allowed both windows to tile. Compact sidebars use shorter labels, and wallpaper previews keep accessible names when captions disappear. Long filenames and tab names can still truncate. We have not checked every scale and locale combination.
- A test resize from 1440 × 900 to 1024 × 768 kept both toolbars reachable. There is no promise of side-by-side tiling below the combined minimum width. Applications outside the managed set rely on Openbox.
- Blood supplies labels, roles and status metadata. The explicit speech shortcut provides an offline summary with eSpeak NG. It cannot replace a screen reader. The Linux backend in the pinned Blood version lacks the AT-SPI integration needed for full Orca traversal. F7 produced nonzero samples on the guest audio monitor. No end-to-end Orca result is claimed.
- The [application workflow](../tests/apps.sh) opens Files help in the middle of a search and verifies that the rest of the query can be typed after Escape. Calendar date navigation and editing, Monitor double-click zoom and Text Editor filename focus use the same desktop test.
- The Dock omits spring magnification when Reduce motion is on. The setting applies to the native Cove UI. Third-party application animations remain independent.

## Search and first paint

[Search timing](../tests/search_timing.py) creates 4,000 files in an isolated guest home. Each file contains `wind` or `solar`. Mixed files add 0, 512, 4,096, 32,768 or 131,072 ASCII bytes in rotation. The nested variant uses 200 directories of 20 files each. The test checks for one filename match and twenty text hits every time.

| Query | Layout | First call | Median of four repeats |
| --- | --- | ---: | ---: |
| `sample-2104` | Tiny | 63.27 ms | 0.45 ms |
| `sample-2104` | Mixed | 63.03 ms | 0.40 ms |
| `sample-2104` | Mixed, nested | 76.54 ms | 2.84 ms |
| `text:solar` | Tiny | 55.40 ms | 46.07 ms |
| `text:solar` | Mixed | 96.21 ms | 97.10 ms |
| `text:solar` | Mixed, nested | 99.11 ms | 96.22 ms |

The initial name query builds the index. Later calls check directory timestamps before ranking matches. The full mixed content scan had a median of 2,719 ms in [0.11](https://github.com/nipunbatra/cove-live/blob/v0.11.0/docs/AUDIT.md). The new scanner avoids Unicode normalization for ASCII text. These measurements cover synthetic files on a warm guest disk. Results depend on file sizes, directory order, encoding and cache state.

The mixed provider emitted its first result in 0.23 ms on the first call. The screen took longer. [The pixel probe](../tests/paint_timing.py) changes the final character of a no-match query to form `text:solar` and checks for the blue source file icon in the matching result. Five runs took 179.5, 170.7, 169.8, 175.2 and 176.8 ms. **Median time from key injection to visible match was 175.2 ms.** This includes input dispatch, the 85 ms debounce, polling and rendering. The probe samples the guest window contents. The Mac display can introduce additional latency.

The same probe timed one launch per app from process creation until red and green controls appeared. Files took 540 ms, Text Editor 520 ms, Calendar 514 ms and Applications 524 ms. These are individual software-rendered launches on a four-core, 4 GiB VM. They measure the first toolbar paint and say little about cold boot or native GPU performance.

## Persistent panels

[panel_cost.py](../tests/panel_cost.py) reads Linux smaps_rollup after ten seconds of idle CPU sampling. PSS apportions shared pages among processes. These totals cover just the panel renderers. They exclude the Python adapters, compositor, other Linux services and Mac host.

| Session | Panels | PSS | Private memory | CPU share of one core |
| --- | --- | ---: | ---: | ---: |
| Fresh | Bar and Dock | 181.1 MiB | 124.9 MiB | 0.1% |
| Fresh | Bar, Dock and Today | 246.3 MiB | 184.2 MiB | 0.1% |
| After the tour and app tests | Bar and Dock | 266.5 MiB | 211.5 MiB | 0.3% |
| After the tour and app tests | Bar, Dock and Today | 337.7 MiB | 277.1 MiB | 0.2% |

The first 0.14 candidate used 275.2 MiB of PSS for the bar and Dock after interaction. We traced much of the growth to the renderer heaps. The revised build puts large, temporary panel allocations in separate mappings and returns unused pages after a burst of paints. That saved 8.7 MiB in the second test. The bar and Dock still use 21.6 MiB more than the 244.9 MiB post-interaction sample in 0.11. Reducing the long-session footprint remains open. The application sequences differ between releases, so these are observations from individual sessions. CPU readings are close to the resolution of the sampler.

## Next milestones

1. **0.15 · Assistive technology.** Connect the Linux UI accessibility tree to AT-SPI and test with Orca. Start with Files search, keyboard selection and modal dialogs. Check spoken labels, focus order and return to the invoking control.
2. **0.16 · Files at scale.** Add multi-selection and cross-window copying, then compare large-folder scrolling and memory with a virtualized list in a standalone Blood app. Measure frame latency, startup and memory using the same data before choosing a component dependency.
3. **0.17 · Window behavior.** Check 100%, 110% and 120% scale at multiple resolutions, including long translated labels. Track CPU and memory over repeated display changes and a one-hour session. Extend window recovery to secondary monitors.
