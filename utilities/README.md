# Classic Workspace utilities in Blood

This package holds the shared logic for two system apps. Keep their interfaces together while the Dock, Files and native window protocol change together. The modules build into one small WebAssembly library. They have no dependency on the JavaScript UI, GTK, the host filesystem or a network connection.

| Module | Responsibility | View and Linux adapter |
| --- | --- | --- |
| [applications.blood](src/applications.blood) | Rank a UTF-8 search and choose between launching, activating and listing windows | [Applications](../guest/library.js) and [catalog](../guest/catalog.py) |
| [activity.blood](src/activity.blood) | Calculate machine percentages and tick deltas, maintain sample history and return a stable order of process indices | [Activity Monitor](../guest/monitor.js) and [Linux counters](../guest/activity.py) |

The view lowercases strings before passing byte slices to Blood. A whole-name match scores higher than a prefix, a word start, an interior substring or a subsequence. Search handles short initials but does no language-specific transliteration.

Process CPU is a percentage of **total VM capacity**. A saturated single thread in a four-vCPU guest approaches 25%. The first reading establishes a baseline. Process identity combines PID and start ticks. Resident memory can include pages shared with other processes. Overall usage comes from total minus available memory. The graph holds the most recent 60 samples. Pausing and resuming skips the gap. The process list is capped at 4,096 entries with positive RSS.

## Build

From the release root with Blood 0.0.27 and wasm-ld on the path, run `sh utilities/build.sh`. You can set `BLOOD` and `BLOOD_WASM_LD` to absolute paths. The script type-checks, runs the native tests, lints and writes [coveutils.wasm](../guest/coveutils.wasm). Rebuild the ISO for deployment. The checked-in module lets the Mac VM boot without a compiler.

## Adding an app

For an ordinary Linux app, install its Debian package and refresh Applications. The [desktop entry standard](https://specifications.freedesktop.org/desktop-entry/latest/) supplies launch metadata. The guest resolves the ID through the system catalog. Only selected handlers in the Linux portal can open project files from Cove.

For a new Cove utility, add a Blood module and tests here, list its exports in [package.blood](package.blood), then add a view and a narrowly scoped data operation in [the guest](../guest/). Keep Linux process launches, data access and authorization on the Linux side. Keep native applications free to use their own toolkits and release cycles.
