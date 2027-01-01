# Cove Live 0.17 verification

The release ISO has SHA-256 `5b5212ec5d92b1624c3a0e835fcd462675de51884dc756fb54357725a60f06ef`. From a checkout of the v0.17.0 tag run `python3 tests/downloads.py ~/Downloads` to verify the two public Mac downloads. It checks the ISO, launcher ZIP, embedded executable and blank disk seed. For a local build run `python3 tests/verify.py dist` on macOS. This checks the release hashes, local app signature, blank disk templates, boot headers, ARM64 executables and required packages in the 838-package inventory.

## Automated suites

| Suite | Passing | What it exercises |
| --- | ---: | --- |
| [CoveKit](../native/src/) | 30 | View definitions, search, policy and settings validation |
| [Blood workspace](../surface/src/tests.blood) | 319 | Desktop, [Kula and Tantu UI](../surface/kit/), [Files interaction and accessible names](../surface/src/tantu_tests.blood), Cove UI, Gallery and [list viewport](../surface/listlab/main.blood) |
| [Classic utilities](../utilities/src/) | 7 | Application matching, CPU and memory calculations and history |
| [Native adapters](native_test.py) | 29 | Files, links, preferences, package simulation and preview routing |
| [Shell services](shell_test.py) | 36 | Real PTY, interrupt, resize, save conflicts, protected paths, drafts, PDF pages, notification history and favorites |
| [Native utilities](instruments_test.py) | 26 | Agenda persistence, event updates, process samples, PID reuse, icon slots, launcher and menu actions |
| [Workspace](workspace_test.py) | 18 | Concurrent edits, file restrictions and local HTTP requests |
| [Navigation](navigation_test.py) | 44 | Tab isolation, stale folders and results, search filters, 12,001 entries, limits, Unicode, event routing and workspace moves |
| [Files, index and controls](polish_test.py) | 44 | Session recovery, privacy exclusions, malformed state, cache freshness, deletion, cancellation, geometry and speech dispatch |
| [Desktop integration](release_test.py) | 33 | Partial matches, cancellation races, stable selection, file identity, icon lookup, wallpaper settings and resized windows |
| [Files and pickers](tantu_files_test.py) | 26 | Drag, confirmation, cancellation, pagination, copy and conflict handling |
| [Integration](integration_test.py) | 38 | Cross-window clipboard, stale references, lazy pages, monitor geometry and process cleanup |
| **Total** | **650** | Additional browser and VM checks below |

Run the Blood tests using the [desktop build instructions](../surface/README.md) and `sh utilities/build.sh`. For the adapter tests use an ARM64 Debian guest with the release files installed under /opt/cove. Copy the test files into the guest and run `python3 -B native_test.py` and `python3 -B shell_test.py`, followed by `python3 -B instruments_test.py`, `python3 -B navigation_test.py`, `python3 -B polish_test.py` and `python3 -B release_test.py`. Run tantu_files_test.py and integration_test.py the same way. All eight use disposable homes. Run the remaining commands from the release folder on the Mac with Python and Playwright 1.58.0 plus Chromium.

```sh
python3 tests/workspace_test.py
python3 tests/desktop.py chromium
python3 tests/website.py
```

To run the website checks against the public deployment, set `COVE_SITE_URL=https://nipunbatra.github.io/cove-live/` when running `tests/website.py`.

The [classic desktop suite](desktop.py) exercises the real local server with mock process launches and an expected HTTP 409 for concurrent edits. The [website suite](website.py) checks 20 screenshots, keyboard navigation, the lightbox, download targets and overflow at 1440, 1024, 390 and 320 pixels. [Desktop](../images/website.png) and [mobile](../images/mobile.png) captures are included.

## Native interaction checks

Use a disposable ARM64 Debian 13 test guest with the same files as the ISO under /opt/cove. Run the following from the repository root. The scripts use separate X displays. Install xvfb, xauth and x11-xserver-utils for these development checks. The guest supplies Openbox, xdotool, python3-xlib, Orca, python3-pyatspi and the speech libraries.

| Command | Coverage |
| --- | --- |
| sh tests/tantu_smoke.sh | Select several rows, cancel a copy, drag, confirm and filter destinations. Check actual bytes on disk. |
| sh tests/multitask.sh | Open two Files windows with Ctrl+Shift+N. Copy a range, paste, test a conflict, then change appearance through Ctrl+K. Each of 1024 × 768, 1280 × 800 and 1440 × 900 runs at 100%, 110% and 120%. |
| sh tests/displays.sh | Two logical RandR monitors on a 2560 × 900 Xvfb display. Remove and reattach the second six times. Check window bounds without changing the root geometry. |
| sh tests/accessibility.sh | Run with an isolated user account and no pre-existing Orca. Query the focused and selected states through pyatspi and assert that the Orca debug trace contains the corresponding speech. Audio goes to a null sink in this fixture. |
| sh tests/reader.sh | Run in the booted VM as the guest user with the default reader setting off. Toggle twice. Check the AT-SPI search field, nonzero PCM in the guest sink monitor and process cleanup. |

The [list timing probe](list_timing.py) is separate from the pass count. Build with Blood 0.0.27 in the same Linux environment as the desktop. Use the real guest runtime library and launch a temporary X server.

```sh
(cd surface && BLOOD_CC=clang-19 BLOOD_CPU=generic BLOOD_CALLS=off blood build listlab.main --offline -o /tmp/listlab)
xvfb-run -a -s '-screen 0 1440x900x24' sh -c 'openbox >/dev/null 2>&1 & sleep 1; python3 tests/list_timing.py /tmp/listlab'
```

For the [one-hour panel check](panel_session.py), enable Today and leave the desktop idle. Run python3 tests/panel_session.py --seconds 3600 --step 60 from a separate console. Each sample lists the PID, CPU clock ticks, PSS and private KiB by renderer. The script rejects restarts. The [0.17 idle run](results/panels-0.17.csv) records a baseline and 60 one-minute intervals. The CPU column is the cumulative mean as a percentage of one logical core. See the [test conditions and interpretation](../docs/AUDIT.md#one-hour-at-idle).

## Search timing

Run `python3 -B search_timing.py` in a guest after copying [the script](search_timing.py) there. It creates 4,000 tiny files in a temporary folder, checks the hit counts on each pass, measures the file provider and removes its data. Add `--mixed` for larger documents and `--nested` to split the files across 200 directories. The first callback timer measures when a file match is available. To include UI work, run `python3 -B paint_timing.py` from the serial console with DISPLAY set and no app windows open. [This probe](paint_timing.py) needs the default 1440 × 900 X11 guest and monitors actual client pixels. Each run creates 4,000 files under a temporary home. Run [panel_cost.py](panel_cost.py) in a quiet guest before and after toggling Today to sample the panel renderers for ten seconds per configuration. See the [desktop audit](../docs/AUDIT.md) for the timings and their scope.

## Boot and interaction checks

- **Apple silicon** booted the final ISO in Cove VM with a fresh 12 GiB virtual disk. The test read a Mac fixture through the read-only share. After shutdown and restart the share was absent and the guest retained [three Files tabs with Downloads active in icon view, dark appearance, violet accent and increased contrast](../images/reboot.png), Git repository, virtual environment and Matplotlib plot. The detached disk passed [the ext4 check](disk-state.py) after both shutdowns.
- **Linux desktop** passed [inside.sh](inside.sh), [session.sh](session.sh), [windows.sh](windows.sh), [instruments.sh](instruments.sh), [navigation.sh](navigation.sh), [chrome.sh](chrome.sh), [tiles.sh](tiles.sh), [apps.sh](apps.sh) and [keyboard.sh](keyboard.sh). The tests exercised real Blood windows, keyboard copy and paste, saving and recovering a draft, running Python in Terminal, launching with F9, paging through pictures, maximizing and restoring. The utilities script launches three native windows under a disposable home, checks the SQLite write and exercises Calculator and Activity Monitor input. The navigation script creates folders through two tabs, closes one tab, moves Files to the second desk, opens Overview and finds Gallery via F9. The chrome script checks double-click maximize and restore, creates a folder in a reopened tab and drags Files between desktops. The tile test checks window bounds at 120% scale on a [1440 × 900 display](../images/tiles.png). The app test checks the frame extents, editor filename and Files search focus, Calendar date shortcuts and SQLite entry, Monitor zoom and launcher speech. The keyboard test opens a matching folder with Ctrl+Return, creates a subfolder to verify the destination and switches between two apps using Overview. The development VM uses software rendering.
- **QEMU** booted the same ISO as an offline ARM64 UEFI optical disc with no data disk. Ctrl+Alt+E opened [Cove Files](../images/optical.png). The VM then shut down through its monitor. See [optical.sh](optical.sh) for the machine configuration. UTM and VirtualBox were not tested.

To repeat the live tests, use a fresh disposable persistent VM. Copy the nine scripts into Projects. With the default panels visible and all other apps closed, run the commands over the serial console as the guest user.

```sh
export DISPLAY=:0
cd ~/Projects
sh inside.sh
sh session.sh
sh windows.sh
sh instruments.sh
sh navigation.sh
sh chrome.sh
sh tiles.sh
sh apps.sh
sh keyboard.sh
sudo poweroff
```

Restart with the same disk, set DISPLAY again and rerun `sh ~/Projects/inside.sh`. After poweroff run `python3 tests/disk-state.py /path/to/CoveData.raw` on the Mac. The VM tests use a private test disk. The distributed disks are blank.

The [reader test](reader.sh) observed nonzero guest audio and the expected focused search field twice. The supervisor reaped Orca and the bridge after both toggles. One exit took 13 quarter-second polls. The test waits up to eight seconds for shutdown.

The test count excludes manual checks and the VM scripts. During development we sent a notification via notify-send, opened a photo, verified the guest volume change with pactl, switched appearance in Control Center and checked Read Selection. F7 in the launcher started eSpeak NG and produced nonzero PCM samples on the virtual audio output monitor. The audio check does not establish speech intelligibility or screen-reader compatibility. Package-manager transactions in the unit tests are simulated. No fresh online installation or upgrade is claimed.
