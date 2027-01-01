# Cove Live desktop audit · 0.5

1 January 2027 · Apple silicon VM at 1440 × 900, Debian ARM64, Blood UI 0.0.27

The fastest way to assess this release is to pick a date on the desktop, type an event, then press F9 and enter `23 * 5`. Both tasks started with dead ends in 0.4. Today showed the time and folder shortcuts. Search could only find applications. In 0.5 the date opens an editable agenda and the calculation continues in Calculator.

This is a workflow comparison. The Cove findings come from the running VM, code inspection and the [tests](../tests/README.md). The reference columns draw on published product guides. There was no side-by-side speed benchmark or accessibility certification.

| Workflow | Reference behavior | Cove Live 0.5 | Remaining gap |
| --- | --- | --- | --- |
| Start work | [elementary OS](https://elementary.io/docs/learning-the-basics) offers an applications grid, search and arithmetic. [Spotlight](https://support.apple.com/guide/mac-help/search-with-spotlight-mchlp1008/mac) searches across content. | F9 searches applications and calculates one binary expression. Return carries the result into Calculator. | No common search across apps, file contents, actions and events. |
| Switch tasks | The [Mac Dock](https://support.apple.com/guide/mac-help/use-the-dock-mh35859/mac) and elementary Dock surface apps and windows. elementary also offers a multitasking view. | Running dots, pins, window menus, tiling, maximize and restore. A separator divides Trash from applications. | No thumbnail overview, spatial workspace switcher or display-aware window restoration. |
| Check the day | The elementary panel clock opens a calendar. [Apple Calendar](https://support.apple.com/guide/calendar/welcome/mac) supports accounts and shared plans. | Menu clock and Today both open Calendar. Select a date to create, edit or delete local entries. | Times are text. No background alerts, recurrence, timezone conversion or account sync. |
| Change settings | [Control Center](https://support.apple.com/guide/mac-help/use-control-center-mchl50f94f8f/mac) and elementary indicators give direct access to common settings. | The sliders icon opens sound, mute, Do Not Disturb, dark appearance and four app shortcuts. | Existing app windows need reopening for a theme change. The panel has no network or display controls. |
| Diagnose load | [Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) shows resource use and process controls. | Blood renders 36 samples, sorts processes and filters by name or PID. CPU uses all virtual cores as the denominator. | Read-only. No per-process I/O or termination. RSS includes shared pages and cannot be summed to estimate total RAM use. |
| Organize files | Both desktops combine a places sidebar, search and multiple views. The [elementary design guide](https://docs.elementary.io/hig/) emphasizes clear hierarchy and consistent controls. | Files separates blue place icons from quieter selection backgrounds. Space previews a file. The editor and Terminal work directly on guest files. | No tabbed folder pairs, cross-window drag and drop, tags or indexed global search. |
| Finish a task | Native desktop apps share keyboard and accessibility conventions. | The 0.5 smoke tests cover input, real window focus, shortcuts, saving and closing. | Screen-reader support, larger text, high DPI and complete keyboard traversal remain unverified. |

## Next milestones

1. **0.6 · Files and navigation.** Implement tabs and a keyboard-driven path field in Blood. Add a cancellable file provider to Applications. Test a large project tree and a read-only Mac share. Require a visible explanation before a write fails.
2. **0.7 · Window management.** Prototype a Blood workspace overview with window previews. Keep focus, tiling and restore positions consistent when changing display size. Test with windows from multiple Linux toolkits.
3. **0.8 · Shared controls and accessibility.** Give native windows live appearance updates, reusable focus indicators and scalable text. Verify every primary action with just a keyboard and exercise screen-reader output before claiming support.

For the next audit, record time to first useful frame, idle CPU, resident memory and search latency on a fixed VM. Software rendering is a real cost in this build. A visually smoother screenshot alone cannot establish a performance improvement.
